"""Export linked Darwin Core term tables and source-linked browsing notes.

Extracted from the existing project export; the scientific processing is unchanged.
See metadata/code_adaptations.md for changes made during repository consolidation.
"""
from pathlib import Path
import math
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
def read(name, directory="tables"):
    return pd.read_csv(ROOT / directory / name).fillna("")

def csv(frame, name, directory="tables"):
    frame.to_csv(ROOT / directory / name, index=False, encoding="utf-8-sig")

def document_data():
    """Create a flat, Darwin Core term-based export alongside richer analysis CSVs.

    Not a validated Darwin Core Archive. Unknowns remain blank. Original IDs and
    all source rows are available through identificationRemarks/eventRemarks.
    """
    events = read("event_inventory.csv", "cleaned")
    insects = read("insect_events.csv", "cleaned").set_index("event_id")
    water = read("water_sites.csv", "cleaned").set_index("event_id")
    mammals = read("mammal_photo_records.csv", "cleaned")
    plant_events = read("plant_observations.csv", "cleaned")
    exported_events = []
    for event in events.to_dict("records"):
        eid, group = event["event_id"], event["group"]
        latitude = longitude = size = ""
        unit = protocol = ""
        if group == "insects":
            source = insects.loc[eid]
            latitude, longitude = source.latitude, source.longitude
            size = 1 if source.protocol == "Moth trap" else 4
            unit = "trap-night" if source.protocol == "Moth trap" else "actions"
            protocol = source.protocol
        elif group == "bog_water" and eid in water.index:
            source = water.loc[eid]
            latitude, longitude = source.latitude, source.longitude
            protocol = source.protocol
            size, unit = (120 if protocol == "Pond dipping" else 60), "actions"
        elif group == "mammals":
            obs = mammals[mammals.event_id == eid]
            pairs = obs.loc[obs.latitude != "", ["latitude", "longitude"]].drop_duplicates()
            if len(pairs) == 1:
                latitude, longitude = pairs.iloc[0]
            protocol = "Camera trap"
        elif group == "birds_bats":
            protocol = event.get("protocol_analysis", "") or event["protocol_raw"]
            if "PC-" in eid:
                size, unit = 10, "minutes"
        else:
            protocol = event["protocol_raw"]
        date = event.get("date", "")
        if date and not str(date).startswith("2026-"):
            date = ""  # Unresolved source year remains in inventory, not standard chronology.
        exported_events.append(dict(
            eventID=f"{group}:{eid}", datasetID="Arran-Lochranza-2026-class-survey",
            eventDate=date, samplingProtocol=protocol,
            sampleSizeValue=size, sampleSizeUnit=unit,
            samplingEffort=event.get("effort_raw", ""), locality=event["site"],
            locationID=event.get("location_raw", ""),
            decimalLatitude=latitude, decimalLongitude=longitude,
            geodeticDatum="WGS84" if latitude != "" else "",
            eventRemarks=f"Original eventID={eid}; {event['provenance']}; {event['metadata_status']}; "
                         f"source={event.get('source_file', '')}:{event.get('source_sheet', '')}:{event.get('source_row', '')}"))
    event_frame = pd.DataFrame(exported_events)
    csv(event_frame, "dwc_event.csv", "cleaned")
    sources = [
        ("insect_occurrences.csv", "insects"),
        ("plant_observations.csv", None),
        ("water_occurrences.csv", "bog_water"),
        ("bird_bat_occurrences.csv", "birds_bats"),
        ("mammal_photo_records.csv", "mammals"),
        ("incidental_observations.csv", "vegetation"),
    ]
    rows = []
    for filename, group_default in sources:
        frame = read(filename, "cleaned")
        for obs in frame.to_dict("records"):
            group = group_default or ("bog_water" if obs["group"] == "bog_plants" else "vegetation")
            # Incidental notes on bog vegetation belong to that source event.
            if filename == "incidental_observations.csv" and "-BOG-" in obs["event_id"]:
                group = "bog_water"
            eid = f"{group}:{obs['event_id']}"
            is_automated = "classifier" in obs.get("protocol", "")
            status = obs.get("status", "present")
            status = status if status in {"present", "absent"} else ""
            count = obs.get("quantity", "")
            if filename in {"plant_observations.csv", "bird_bat_occurrences.csv", "mammal_photo_records.csv", "incidental_observations.csv"}:
                count = ""  # Ordinal DAFOR, classifier outputs and images are not animal censuses.
            remarks = f"source={obs['source_file']}:{obs['source_sheet']}:{obs['source_row']}; original label={obs.get('taxon_raw', obs['taxon'])}"
            if is_automated:
                remarks += "; automated prediction; not manually verified"
            if obs.get("dafor_category"):
                remarks += f"; DAFOR={obs['dafor_category']}"
            if obs.get("note"):
                remarks += "; " + obs["note"]
            # Field-note/common-name labels stay out of scientificName.
            taxon = obs["taxon"]
            scientific = "" if filename == "incidental_observations.csv" and (
                "field" in taxon or "Unassigned" in taxon or "Aves (" in taxon) else taxon
            rows.append(dict(
                occurrenceID=obs["record_id"], eventID=eid,
                scientificName=scientific, verbatimIdentification=obs.get("taxon_raw", taxon),
                taxonRank=obs.get("taxon_rank", ""), occurrenceStatus=status,
                basisOfRecord="MachineObservation" if is_automated or group == "mammals" else "HumanObservation",
                organismQuantity=count, organismQuantityType="individuals" if count != "" else "",
                eventDate=obs.get("date", "") if not is_automated else "",
                locality=obs.get("site", ""), locationID=obs.get("location", ""),
                decimalLatitude=obs.get("latitude", ""), decimalLongitude=obs.get("longitude", ""),
                identificationVerificationStatus="Unverified automated label" if is_automated else "As supplied by survey group",
                identificationRemarks=remarks))
    occurrences = pd.DataFrame(rows)
    # Some vegetation suffix IDs have no Event Core. Add explicit incomplete
    # events so downstream joins never silently discard their occurrences.
    for missing in sorted(set(occurrences.eventID) - set(event_frame.eventID)):
        part = occurrences[occurrences.eventID == missing]
        original = missing.split(":", 1)[1]
        event_frame = pd.concat([event_frame, pd.DataFrame([dict(
            eventID=missing, datasetID="Arran-Lochranza-2026-class-survey",
            eventDate=part.eventDate.iloc[0], locality="South" if original.startswith("SS-") else "North",
            eventRemarks="Occurrence-only event; source Event Core crosswalk unresolved")])], ignore_index=True)
    csv(event_frame, "dwc_event.csv", "cleaned")
    csv(occurrences, "dwc_occurrence.csv", "cleaned")

    # A targeted evidence subset supports regeneration discussion. Notes are
    # presence observations; this is not a designed browsing-rate survey.
    plants = read("plant_observations.csv", "cleaned")
    hawthorn = plants[(plants.site == "South") & (plants.taxon == "Crataegus monogyna") &
                     plants.target_note.str.contains("graz", case=False)].copy()
    hawthorn["note_class"] = hawthorn.target_note.map(
        lambda note: "Recorded as ungrazed" if "ungrazed" in note.lower() else "Browsing/grazing noted")
    csv(hawthorn, "hawthorn_browsing_notes.csv")
    fig, ax = plt.subplots(figsize=(7, 5))
    for label, color, marker in [("Browsing/grazing noted", "#b65d3d", "o"),
                                  ("Recorded as ungrazed", "#2f7c72", "s")]:
        part = hawthorn[hawthorn.note_class == label]
        ax.scatter(part.longitude, part.latitude, c=color, marker=marker, s=80, label=label)
        for point in part.itertuples():
            ax.annotate(f"row {point.source_row}", (point.longitude, point.latitude),
                        xytext=(5, 5), textcoords="offset points", fontsize=8)
    # 1 degree longitude is shorter than 1 degree latitude at this latitude.
    ax.set_aspect(1 / math.cos(math.radians(55.7)))
    ax.ticklabel_format(style="plain", useOffset=False)
    ax.set_xlabel("Longitude (WGS84)")
    ax.set_ylabel("Latitude (WGS84)")
    ax.set_title("South hawthorn: recorded browsing/grazing notes")
    ax.legend(frameon=False, fontsize=8)
    fig.text(.025, .015, "Selected target notes, not a complete inventory. Source rows refer to the final South vegetation sheet.", fontsize=7)
    fig.tight_layout(rect=(0, .05, 1, 1))
    fig.savefig(ROOT / "figures/hawthorn_browsing_notes.png", dpi=180)
    plt.close(fig)
    return hawthorn

if __name__=='__main__': document_data()
