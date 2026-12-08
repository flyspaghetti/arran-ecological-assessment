"""Local spatial cross-checks against public NatureScot polygon data.

No private coordinates are sent to a service by this analysis. Public GIS files
are read locally. Survey positions are not a substitute for site boundaries.
Requires build_analysis.py outputs, shapely and pyproj.
"""
from pathlib import Path
import json
import math
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as PlotPolygon, Patch, Circle
from matplotlib.ticker import MaxNLocator
import numpy as np
import pandas as pd
from pyproj import Transformer
from shapely.geometry import Point, shape, mapping, box
from shapely.ops import transform, unary_union, nearest_points

ROOT = Path(__file__).resolve().parents[1]
GIS = ROOT / "raw/deskstudy"
OUT = ROOT / "cleaned/spatial"
OUT.mkdir(exist_ok=True)
PROJECT = Transformer.from_crs(4326, 27700, always_xy=True)
BACK = Transformer.from_crs(27700, 4326, always_xy=True)


def read(name):
    return pd.read_csv(ROOT / "cleaned" / name)


def csv(frame, name):
    frame.to_csv(ROOT / "tables" / name, index=False, encoding="utf-8-sig")


def layer(filename):
    data = json.loads((GIS / filename).read_text())
    if data.get("exceededTransferLimit"):
        raise ValueError("Source GIS query was truncated")
    return [(f["properties"], transform(PROJECT.transform, shape(f["geometry"])))
            for f in data["features"]]


def same_location_acoustics(plants):
    events = read("bird_bat_events.csv").fillna("")
    linked = []
    for row in events.itertuples():
        if not row.location:
            continue
        matches = plants[(plants.location == row.location) & (plants.site == row.site)]
        pairs = matches[["latitude", "longitude"]].dropna().drop_duplicates()
        if len(pairs) != 1:
            continue
        lat, lon = pairs.iloc[0]
        linked.append(dict(event_id=row.event_id, site=row.site, protocol=row.protocol,
                           location=row.location, latitude=lat, longitude=lon,
                           source_plant_records="|".join(matches.record_id),
                           coordinate_source="Exact shared what3words; one consistent source coordinate",
                           source_habitat=" | ".join(sorted(set(matches.habitat))),
                           verification_status="Location linked; acoustic labels still unverified"))
    frame = pd.DataFrame(linked)
    csv(frame, "acoustic_exact_location_links.csv")
    return frame


def survey_positions(plants, linked_audio):
    rows = []
    plant_geocoded = plants.dropna(subset=["latitude", "longitude"])
    for (site, lat, lon), frame in plant_geocoded.groupby(["site", "latitude", "longitude"]):
        rows.append(dict(position_id=f"plant:{site}:{lat:.7f}:{lon:.7f}", site=site,
                         source_type="Plant location", latitude=lat, longitude=lon,
                         source_ids="|".join(frame.record_id),
                         habitats=" | ".join(sorted(set(frame.habitat))),
                         location=" | ".join(sorted(set(frame.location.fillna("")))),
                         position_note="Unique coordinate pair, not an independent replicate"))
    insects = read("insect_events.csv")
    for row in insects.dropna(subset=["latitude", "longitude"]).itertuples():
        rows.append(dict(position_id="insect:" + row.event_id, site=row.site,
                         source_type="Moth trap" if row.protocol == "Moth trap" else "Terrestrial invertebrate point",
                         latitude=row.latitude, longitude=row.longitude, source_ids=row.event_id,
                         habitats=row.habitat, location="", position_note=row.event_metadata_source))
    water = read("water_sites.csv")
    for row in water.itertuples():
        rows.append(dict(position_id="water:" + row.event_id, site=row.site,
                         source_type=row.protocol, latitude=row.latitude, longitude=row.longitude,
                         source_ids=row.event_id, habitats="", location=row.location,
                         position_note="Aquatic site-level location"))
    cameras = read("mammal_photo_records.csv").dropna(subset=["latitude", "longitude"])
    for (site, camera, lat, lon), frame in cameras.groupby(["site", "camera", "latitude", "longitude"]):
        rows.append(dict(position_id=f"camera:{site}:{camera}", site=site, source_type="Camera location",
                         latitude=lat, longitude=lon, source_ids="|".join(frame.record_id),
                         habitats=" | ".join(sorted(set(frame.habitat.fillna("")))), location=camera,
                         position_note="Consistent North occurrence coordinates; South locations unresolved"))
    if not linked_audio.empty:
        for (site, lat, lon), frame in linked_audio.groupby(["site", "latitude", "longitude"]):
            rows.append(dict(position_id=f"audio:{site}:{lat}:{lon}", site=site,
                             source_type="Linked AudioMoth location", latitude=lat, longitude=lon,
                             source_ids="|".join(frame.event_id), habitats=" | ".join(sorted(set(frame.source_habitat))),
                             location=" | ".join(sorted(set(frame.location))),
                             position_note="Exact cross-group location match; not an identification validation"))
    return pd.DataFrame(rows)


def polygons(g):
    if g.is_empty:
        return []
    if g.geom_type == "Polygon":
        return [g]
    return [p for item in g.geoms for p in polygons(item)]


def draw_layer(ax, features, extent, color, alpha=.25, hatch=None, zorder=1):
    crop = box(*extent)
    for properties, geometry in features:
        if not geometry.intersects(crop):
            continue
        for poly in polygons(geometry.intersection(crop)):
            xy = np.array(poly.exterior.coords)
            ax.add_patch(PlotPolygon(xy, facecolor=color, edgecolor=color,
                                    linewidth=.7, alpha=alpha, hatch=hatch, zorder=zorder))
            # Clear any polygon holes so they are not shown as protected land.
            for ring in poly.interiors:
                ax.add_patch(PlotPolygon(np.array(ring.coords), facecolor="white", edgecolor=color,
                                        linewidth=.4, zorder=zorder+.01))


def main():
    warnings.filterwarnings("ignore", category=DeprecationWarning, message="The 'shapely.ops.transform")
    plants = read("plant_observations.csv")
    linked = same_location_acoustics(plants)
    positions = survey_positions(plants, linked)
    layers = {"sssi": layer("sssi_arran.geojson"), "spa": layer("spa_arran.geojson"),
              "awi": layer("awi_northern_arran_context.geojson")}
    unions = {name: unary_union([g for _, g in features]) for name, features in layers.items()}
    rows = []
    for row in positions.to_dict("records"):
        x, y = PROJECT.transform(row["longitude"], row["latitude"])
        point = Point(x, y)
        row.update(easting=x, northing=y)
        for name, geometry in unions.items():
            inside = geometry.covers(point)
            boundary_distance = geometry.boundary.distance(point) if inside else geometry.distance(point)
            row[name + "_inside_reference_polygon"] = inside
            row[name + "_boundary_distance_m"] = boundary_distance
            row[name + "_within_30m_boundary"] = boundary_distance <= 30
        row["awi_categories_at_position"] = " | ".join(sorted(set(
            props.get("ANTIQUITY", "") for props, geom in layers["awi"] if geom.covers(point))))
        rows.append(row)
    frame = pd.DataFrame(rows)
    csv(frame, "survey_positions_protected_overlay.csv")
    features = []
    for row in frame.to_dict("records"):
        features.append(dict(type="Feature", geometry=mapping(Point(row["longitude"], row["latitude"])), properties=row))
    (OUT / "survey_positions.geojson").write_text(json.dumps(dict(type="FeatureCollection", features=features), ensure_ascii=False), encoding="utf-8")
    summary = frame.groupby(["site", "source_type"]).agg(
        recorded_positions=("position_id", "size"),
        sssi_inside=("sssi_inside_reference_polygon", "sum"),
        sssi_within_30m_boundary=("sssi_within_30m_boundary", "sum"),
        spa_inside=("spa_inside_reference_polygon", "sum"),
        spa_nearest_distance_m=("spa_boundary_distance_m", "min"),
        awi_inside=("awi_inside_reference_polygon", "sum"),
        awi_within_30m_boundary=("awi_within_30m_boundary", "sum")).reset_index()
    csv(summary, "protected_overlay_summary.csv")
    context_rows = []
    for name, data in layers.items():
        for props, geom in data:
            context_rows.append(dict(layer=name, name=props.get("NAME", props.get("SITE_NAME", "")),
                                     source_id=props.get("PA_CODE", props.get("OBJECTID", "")),
                                     category=props.get("ANTIQUITY", props.get("TYPE", "")),
                                     valid_geometry=geom.is_valid))
    csv(pd.DataFrame(context_rows), "public_gis_feature_inventory.csv")
    regional_checks = []
    for label, filename in [("SAC", "sac_context.geojson"), ("LNR", "lnr_context.geojson")]:
        if not (GIS / filename).exists():
            continue
        data = layer(filename)
        if not data:
            regional_checks.append(dict(designation=label, name="No polygon returned in public regional context",
                                        source_features=0, recorded_positions_inside=0,
                                        nearest_recorded_position_distance_m=math.nan,
                                        interpretation="Empty query result for the defined regional context only"))
        else:
            names = sorted(set(props.get("NAME", "") for props,_ in data))
            for name in names:
                geom = unary_union([g for p,g in data if p.get("NAME", "") == name])
                points = [Point(r.easting,r.northing) for r in frame.itertuples()]
                regional_checks.append(dict(designation=label, name=name,
                                            source_features=sum(p.get("NAME", "") == name for p,_ in data),
                                            recorded_positions_inside=sum(geom.covers(p) for p in points),
                                            nearest_recorded_position_distance_m=min(geom.distance(p) for p in points),
                                            interpretation="Distance to recorded positions, not parcel distance or functional influence"))
    csv(pd.DataFrame(regional_checks), "additional_designation_screen.csv")
    # Two panel views share one geographic reference but show different scales.
    x0, y0, x1, y1 = frame.easting.min(), frame.northing.min(), frame.easting.max(), frame.northing.max()
    study_centre = Point(frame.easting.median(), frame.northing.median())
    nearest_spa = nearest_points(study_centre, unions["spa"])[1]
    extents = [(min(x0, nearest_spa.x)-400, min(y0, nearest_spa.y)-500,
                max(x1, nearest_spa.x)+500, y1+500), None]
    # Derive the close-up from the central cluster; retain outlying source positions in the overview.
    central = frame[(frame.longitude >= -5.295) & (frame.longitude <= -5.265)]
    extents[1] = (central.easting.min()-150, central.northing.min()-150,
                  central.easting.max()+150, central.northing.max()+150)
    plt.rcParams.update({"font.family":"DejaVu Sans", "font.size":9})
    fig, axes = plt.subplots(1, 2, figsize=(13, 7))
    colors = {"North":"#157c84", "South":"#b45c30"}
    for ax, extent, title in zip(axes, extents, ["Designation context", "Recorded survey positions"]):
        ax.set_facecolor("#fafaf7")
        draw_layer(ax, layers["sssi"], extent, "#9f84b8", alpha=.25)
        draw_layer(ax, layers["spa"], extent, "#426d9b", alpha=.25, hatch="//", zorder=1.1)
        ancient = [(p,g) for p,g in layers["awi"] if "Ancient (" in p.get("ANTIQUITY", "")]
        plantation = [(p,g) for p,g in layers["awi"] if "plantation" in p.get("ANTIQUITY", "").lower()]
        draw_layer(ax, ancient, extent, "#569744", alpha=.45, zorder=2)
        draw_layer(ax, plantation, extent, "#8b9b41", alpha=.4, hatch="..", zorder=2)
        for site in ["North", "South"]:
            part = frame[(frame.site == site) & (frame.source_type != "Moth trap")]
            ax.scatter(part.easting, part.northing, s=14, color=colors[site],
                       edgecolor="white", linewidth=.25, alpha=.85, zorder=4)
            traps = frame[(frame.site == site) & (frame.source_type == "Moth trap")]
            ax.scatter(traps.easting, traps.northing, s=95, marker="*", color=colors[site],
                       edgecolor="#202020", linewidth=.6, zorder=5)
        ax.set_xlim(extent[0], extent[2]);ax.set_ylim(extent[1], extent[3]);ax.set_aspect("equal")
        ax.ticklabel_format(style="plain", useOffset=False);ax.set_title(title)
        ax.set_xlabel("Easting (British National Grid, m)");ax.set_ylabel("Northing (m)")
        ax.xaxis.set_major_locator(MaxNLocator(4));ax.yaxis.set_major_locator(MaxNLocator(5))
        ax.tick_params(axis="x", labelrotation=25)
        length = 500
        sx, sy = extent[0]+100, extent[1]+130
        ax.plot([sx,sx+length],[sy,sy],color="#222",linewidth=2);ax.text(sx,sy+50,"500 m",fontsize=8)
    legend = [Patch(facecolor="#9f84b8", alpha=.4, label="Arran Northern Mountains SSSI"),
              Patch(facecolor="#426d9b", alpha=.4, hatch="//", label="Arran Moors SPA"),
              Patch(facecolor="#569744", alpha=.6, label="AWI: ancient, semi-natural origin"),
              Patch(facecolor="#8b9b41", alpha=.5, hatch="..", label="AWI: long-established plantation origin"),
              plt.Line2D([],[],marker="o",color="none",markerfacecolor=colors["North"],label="North recorded position"),
              plt.Line2D([],[],marker="o",color="none",markerfacecolor=colors["South"],label="South recorded position")]
    fig.legend(handles=legend, loc="lower center", ncol=3, frameon=False, fontsize=8,
               bbox_to_anchor=(.5,.045))
    fig.suptitle("Survey positions and published designation / woodland inventory polygons",fontsize=13)
    fig.text(.02,.012,"NatureScot GIS downloaded 4 Dec 2026. Contains OS data (source credits retained in raw metadata).\n"
             "Points are recorded locations, not site boundaries or independent replicates. Boundary distances require positional checks.",fontsize=7)
    fig.tight_layout(rect=(0,.15,1,.94))
    fig.savefig(ROOT / "figures/protected_context_and_survey_positions.png", dpi=180)
    plt.close(fig)
    resources = pd.read_csv(ROOT / "tables/small_wainscot_resource_matches.csv")
    local_rows = []
    for i, source in enumerate(resources.to_dict("records"), 1):
        x, y = PROJECT.transform(source["plant_longitude"], source["plant_latitude"])
        point = Point(x,y);inside=unions["sssi"].covers(point)
        distance = unions["sssi"].boundary.distance(point)
        source.update(resource_number=i, easting=x, northing=y,
                      sssi_inside_reference_polygon=inside, sssi_boundary_distance_m=distance,
                      sssi_within_30m_boundary=distance<=30)
        local_rows.append(source)
    local = pd.DataFrame(local_rows)
    csv(local, "small_wainscot_resources_designation_context.csv")
    tx, ty = PROJECT.transform(float(local.iloc[0].trap_longitude),float(local.iloc[0].trap_latitude))
    extent=(min(tx,local.easting.min())-65,min(ty,local.northing.min())-65,
            max(tx,local.easting.max())+65,max(ty,local.northing.max())+65)
    fig,ax=plt.subplots(figsize=(7,6))
    ax.set_facecolor("#fafaf7")
    draw_layer(ax,layers["sssi"],extent,"#9f84b8",alpha=.25)
    ax.scatter(local.easting,local.northing,s=100,facecolor="#f5d767",edgecolor="#333",zorder=4)
    for r in local.itertuples():
        ax.annotate(str(r.resource_number),(r.easting,r.northing),xytext=(8,5),textcoords="offset points",fontweight="bold")
    ax.add_patch(Circle((tx,ty),30,fill=False,edgecolor="#643f78",linestyle="--",linewidth=1.2,zorder=3))
    ax.scatter([tx],[ty],marker="*",s=200,color="#643f78",edgecolor="white",linewidth=.7,zorder=5)
    ax.annotate("Moth trap",(tx,ty),xytext=(-58,-30),textcoords="offset points",color="#643f78")
    ax.set_xlim(extent[0],extent[2]);ax.set_ylim(extent[1],extent[3]);ax.set_aspect("equal")
    ax.ticklabel_format(style="plain",useOffset=False);ax.xaxis.set_major_locator(MaxNLocator(4));ax.yaxis.set_major_locator(MaxNLocator(5))
    ax.tick_params(axis="x",labelrotation=25)
    ax.set_xlabel("Easting (British National Grid, m)");ax.set_ylabel("Northing (m)")
    ax.set_title("Candidate larval resources and the SSSI reference boundary")
    ax.legend(handles=[Patch(facecolor="#9f84b8",alpha=.4,label="Arran Northern Mountains SSSI"),
                       plt.Line2D([],[],marker="o",color="none",markerfacecolor="#f5d767",markeredgecolor="#333",label="Carex flacca record (numbered)"),
                       plt.Line2D([],[],color="#643f78",linestyle="--",label="Reported trap coordinate uncertainty: 30 m")],
              loc="lower right",fontsize=8,framealpha=.95)
    fig.text(.025,.015,"Public NatureScot polygon; record positions retained from survey sources.\n"
             "Resource distribution is descriptive; no breeding origin or movement route inferred.",fontsize=8)
    fig.tight_layout(rect=(0,.07,1,1));fig.savefig(ROOT / "figures/moth_resources_sssi_boundary.png",dpi=180);plt.close(fig)
    result = dict(recorded_positions=len(frame), linked_acoustic_events=len(linked),
                  sources={k:len(v) for k,v in layers.items()},
                  metric_crs="EPSG:27700", source_crs="EPSG:4326",
                  coordinate_transform_accuracy_m=PROJECT.accuracy,
                  caution="30 m boundary flag is a screening threshold, not a measured error radius. Points do not establish parcel overlap or habitat areas.")
    (ROOT / "audit/spatial_analysis_summary.json").write_text(json.dumps(result,indent=2))
    print(summary.round(1).to_string(index=False))
    print(json.dumps(result,indent=2))


if __name__ == "__main__":
    main()
