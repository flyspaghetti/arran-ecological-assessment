"""Prepare traceable Arran survey tables and exploratory figures.

Run from any directory with Python 3, pandas, openpyxl, numpy, matplotlib
and PyMuPDF installed. Raw workbooks are read without being modified.
Every output observation retains its workbook, sheet and Excel row.
"""

from pathlib import Path
from collections import Counter
from datetime import datetime
import json
import math
import re
import warnings

import fitz
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from openpyxl import load_workbook


ROOT = Path(__file__).resolve().parents[1]
ISSUES = []
ALIASES = {
    "Aranae": "Araneae", "Aranea": "Araneae",
    "Deschampia cespitosa": "Deschampsia cespitosa",
    "Deschampia flexuosa": "Deschampsia flexuosa",
    "Juncus effesus": "Juncus effusus",
    "Vaccinum myrtillus": "Vaccinium myrtillus",
    "Rhododedron ponticum": "Rhododendron ponticum",
    "Rhodendron ponticum": "Rhododendron ponticum",
    "Rohododendron ponticum": "Rhododendron ponticum",
    "Rubus fruticosis": "Rubus fruticosus",
    "Rubus fruticosa": "Rubus fruticosus",
    "Nardus Stricta": "Nardus stricta",
    "Certhia familaris": "Certhia familiaris",
    "Fringillia coelebs": "Fringilla coelebs",
    "Fingillia coelebs": "Fringilla coelebs",
    "Fingilla coelebs": "Fringilla coelebs",
    "Corvus monedula": "Coloeus monedula",
    "Corvus modedula": "Coloeus monedula",
    "Tachybatus ruficollis": "Tachybaptus ruficollis",
    "Turdus illiacus": "Turdus iliacus",
    "Phyloscopus inornatus": "Phylloscopus inornatus",
    "Pleoctus austriacus": "Plecotus austriacus",
    "Plectous austriacus": "Plecotus austriacus",
    "Plectous auritus": "Plecotus auritus",
    "Plectos auritus": "Plecotus auritus",
    "Pipistellus pipistrellus": "Pipistrellus pipistrellus",
    "Myotis natterei": "Myotis nattereri",
}
PC_SITES = {
    "BBS-PC-149-1": ("North", "N1", "AM"),
    "BBS-PC-149-2": ("North", "N2", "AM"),
    "BBS-PC-159-4": ("North", "N3", "AM"),
    "BBS-PC-159-5": ("North", "N1", "PM"),
    "BBS-PC-159-6": ("North", "N2", "PM"),
    "BBS-PC-159-7": ("North", "N3", "PM"),
    "BBS-PC-159-1": ("South", "S1", "AM"),
    "BBS-PC-159-2": ("South", "S2", "AM"),
    "BBS-PC-159-3": ("South", "S3", "AM"),
    "BBS-PC-159-8": ("South", "S1", "PM"),
    "BBS-PC-159-9": ("South", "S2", "PM"),
    "BBS-PC-159-10": ("South", "S3", "PM"),
}


def text(value):
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value).replace("\xa0", " ")).strip()


def number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return math.nan


def coordinate(value):
    value = text(value)
    match = re.search(r"[-+]?\d+(?:\.\d+)?", value)
    if not match:
        return math.nan
    result = float(match.group())
    if re.search(r"[WS]", value, re.I):
        result = -abs(result)
    return result


def in_study_area(lat, lon):
    # Broad regional plausibility check, not a site boundary or habitat test.
    return 55.68 < lat < 55.73 and -5.32 < lon < -5.24


def issue(group, source_row, field, original, action, reason):
    ISSUES.append(dict(group=group, source_row=source_row, field=field,
                       original=text(original), action=action, reason=reason))


def canonical(value):
    name = text(value)
    if name.lower() in {"", "na", "n/a", "none"}:
        return ""
    return ALIASES.get(name, name)


def iso_date(value, force_vegetation_year=False):
    """Parse source dates; only the explicitly confirmed vegetation year is fixed."""
    if not text(value):
        return ""
    try:
        parsed = value if isinstance(value, datetime) else pd.to_datetime(
            text(value), dayfirst=True)
        if force_vegetation_year:
            parsed = parsed.replace(year=2026)
        return parsed.strftime("%Y-%m-%d")
    except (TypeError, ValueError, AttributeError):
        return ""


def records(path, sheet, header_row=1, end_row=None):
    """Read a table block while retaining row identity and original values."""
    workbook = load_workbook(path, read_only=True, data_only=True)
    worksheet = workbook[sheet]
    headers = [text(v) for v in next(worksheet.iter_rows(
        min_row=header_row, max_row=header_row, values_only=True))]
    if sheet == "Associated Occurrences" and header_row == 18:
        headers[1] = "occurrenceID"  # The embedded plant table repeats eventID.
    result = []
    for row_number, values in enumerate(worksheet.iter_rows(
            min_row=header_row + 1, max_row=end_row, values_only=True), header_row + 1):
        if not any(text(value) for value in values):
            continue
        item = {key or f"unnamed_column_{i + 1}": value
                for i, (key, value) in enumerate(zip(headers, values))}
        item.update(source_file=str(path.relative_to(ROOT)), source_sheet=sheet,
                    source_row=row_number)
        result.append(item)
    return result


def site_from_event(event_id):
    if event_id in PC_SITES:
        return PC_SITES[event_id][0]
    return {"NS": "North", "SS": "South"}.get(event_id[:2], "Unknown")


def base_record(item, group, event_id):
    return dict(record_id=f"{group}:{item['source_sheet']}:{item['source_row']}",
                group=group, event_id=event_id, site=site_from_event(event_id),
                date_raw=text(item.get("eventDate")),
                date=iso_date(item.get("eventDate")),
                source_file=item["source_file"], source_sheet=item["source_sheet"],
                source_row=item["source_row"])


def normal_name(item, value, group):
    original = text(value)
    name = canonical(value)
    if name and original != name:
        issue(group, item["source_row"], "scientificName", original, name,
              "Explicit spelling/synonym crosswalk; original retained")
    return name


def distance_m(lat1, lon1, lat2, lon2):
    if not all(math.isfinite(v) for v in [lat1, lon1, lat2, lon2]):
        return math.nan
    p1, p2 = math.radians(lat1), math.radians(lat2)
    delta_p, delta_l = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(delta_p / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(delta_l / 2) ** 2
    return 6371008.8 * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def save_csv(frame, filename, folder="tables"):
    frame.to_csv(ROOT / folder / filename, index=False, encoding="utf-8-sig")


def prepare_insects():
    path = (ROOT / "raw/insects/Insect (Non-Aquatic Invertebrate Group)/COMBINED INSECT DATA COPY.xlsx")
    event_rows = records(path, "Sampling Events")
    events = {text(item["eventID"]): item for item in event_rows if text(item.get("eventID"))}
    occurrences = []
    event_id = ""
    for item in records(path, "Associated Occurrences"):
        event_id = text(item.get("eventID")) or event_id
        if not item.get("occurrenceID"):
            continue
        row = base_record(item, "insects", event_id)
        row.update(occurrence_id_original=text(item.get("occurrenceID")),
                   event_id_original=text(item.get("eventID")),
                   taxon_raw=text(item.get("scientificName")),
                   taxon=normal_name(item, item.get("scientificName"), "insects"),
                   taxon_rank=text(item.get("taxonRank")),
                   quantity=number(item.get("organismQuantity")),
                   status=text(item.get("occurrenceStatus")).lower(),
                   latitude=coordinate(item.get("decimalLatitude")),
                   longitude=coordinate(item.get("decimalLongitude")))
        occurrences.append(row)
    occurrence_frame = pd.DataFrame(occurrences)
    for index, row in occurrence_frame.iterrows():
        core = events.get(row.event_id)
        date = iso_date(core.get("eventDate")) if core else (
            "2026-09-14" if row.event_id.startswith("NS-") else "")
        if date and row.date != date:
            issue("insects", row.source_row, "eventDate", row.date_raw, date,
                  "Use linked Event Core date; missing North event dates supported by v4")
        occurrence_frame.loc[index, "date"] = date
    normal_events = []
    for event_id in sorted(set(events) | set(occurrence_frame.event_id)):
        source = events.get(event_id)
        part = event_id.rsplit("-", 1)[-1]
        match = re.match(r"(AG|BG|B|H|S|W)", part)
        habitat = {"AG": "Acid grassland", "BG": "Bog", "B": "Bracken",
                   "H": "Heathland", "S": "Scrub", "W": "Woodland"}.get(
                       match.group() if match else "", "Woodland trap")
        protocol = "Moth trap" if "-MT-" in event_id else (
            "Branch beating" if habitat == "Woodland" else "Sweep net")
        event_occurrences = occurrence_frame[occurrence_frame.event_id == event_id]
        lat = coordinate(source.get("decimalLatitude")) if source else math.nan
        lon = coordinate(source.get("decimalLongitude")) if source else math.nan
        if not source:
            issue("insects", "", "eventID", event_id, "Create inferred event metadata",
                  "Occurrence refers to an event missing from Event Core; habitat/effort supported by v4")
        if not in_study_area(lat, lon):
            valid = event_occurrences[event_occurrences.apply(
                lambda row: in_study_area(row.latitude, row.longitude), axis=1)]
            pairs = valid[["latitude", "longitude"]].drop_duplicates()
            if len(pairs) == 1:
                new_lat, new_lon = pairs.iloc[0]
                issue("insects", source["source_row"] if source else "", "coordinates",
                      f"{lat}, {lon}", f"{new_lat}, {new_lon}",
                      "Use the single consistent valid coordinate in associated occurrences")
                lat, lon = new_lat, new_lon
            else:
                lat, lon = math.nan, math.nan
        positive = event_occurrences[event_occurrences.status == "present"]
        ticks = positive[positive.taxon == "Ixodida"].quantity.sum()
        total = positive.quantity.sum(min_count=1)
        if positive.empty and (event_occurrences.status == "absent").any():
            total = 0.0
        normal_events.append(dict(event_id=event_id, site=site_from_event(event_id),
                                  habitat=habitat, protocol=protocol,
                                  date=iso_date(source.get("eventDate")) if source else "2026-09-14",
                                  event_metadata_source="Event Core" if source else "Occurrence + v4",
                                  latitude=lat, longitude=lon,
                                  effort_actions=math.nan if protocol == "Moth trap" else 4,
                                  caught_total=total, caught_ticks=ticks,
                                  caught_other=total - ticks,
                                  recorded_labels=positive.taxon.nunique()))
    event_frame = pd.DataFrame(normal_events)
    save_csv(occurrence_frame, "insect_occurrences.csv", "cleaned")
    save_csv(event_frame, "insect_events.csv", "cleaned")
    terrestrial = event_frame[event_frame.protocol != "Moth trap"]
    summary = terrestrial.groupby(["site", "habitat", "protocol"]).agg(
        sample_points=("event_id", "size"), caught_total=("caught_total", "sum"),
        caught_ticks=("caught_ticks", "sum"), caught_other=("caught_other", "sum"),
        mean_caught=("caught_total", "mean"), mean_other=("caught_other", "mean"),
        mapped_points=("latitude", "count")).reset_index()
    save_csv(summary, "insect_habitat_summary.csv")
    return event_frame, occurrence_frame, summary


def prepare_plants():
    path = ROOT / "raw/vegetation/event_ipt_VegGroup_v2.xlsx"
    sources = [(path, "Associated Occurrences - North ", 1),
               (path, "Associated Occurances - South ^", 1),
               (ROOT / "raw/bog/Excel Bog (1).xlsx", "Associated Occurrences", 18)]
    plants = []
    for source, sheet, header_row in sources:
        event_id = ""
        for item in records(source, sheet, header_row):
            event_id = text(item.get("eventID")) or event_id
            raw_name = item.get("scientificName")
            if not text(raw_name):
                continue
            row = base_record(item, "bog_plants" if header_row == 18 else "plants", event_id)
            row.update(occurrence_id_original=text(item.get("occurrenceID")),
                       taxon_raw=text(raw_name), taxon=normal_name(item, raw_name, "plants"),
                       habitat=text(item.get("Habitat type", item.get("Habitat.type"))),
                       habitat_code=text(item.get("Phase 1 Habitat Code (JNCC)",
                                                  item.get("Phase.1.Habitat.Code..JNCC."))).upper(),
                       dafor=text(item.get("Abundance (DAFOR)", item.get("Abundance..DAFOR."))),
                       location=text(item.get("what3words", item.get("What3Words"))).lstrip("/"),
                       latitude=coordinate(item.get("decimalLatitude")),
                       longitude=coordinate(item.get("decimalLongitude")),
                       target_note=text(item.get("TargetNotes")),
                       incidental_note=text(item.get("Target Notes")) if header_row == 18 else "")
            corrected_date = iso_date(item.get("eventDate"), force_vegetation_year=True)
            if corrected_date != row["date"]:
                issue("plants", item["source_row"], "eventDate", row["date_raw"], corrected_date,
                      "Vegetation group confirmed that all field dates are in 2026; v4 section 8")
            row["date"] = corrected_date
            if "neutral grassland" in row["habitat"].lower() and row["habitat_code"] == "B1.2":
                issue("plants", item["source_row"], "habitat code/name", "Neutral grassland / B1.2",
                      "Retain both source fields; classification confirmation pending",
                      "Description conflicts with acidic-grassland code; do not infer a habitat correction")
            if not in_study_area(row["latitude"], row["longitude"]):
                issue("plants", item["source_row"], "coordinates",
                      f"{row['latitude']}, {row['longitude']}", "Retain record; omit from map",
                      "Missing or regionally implausible coordinate")
                row["latitude"], row["longitude"] = math.nan, math.nan
            plants.append(row)
    frame = pd.DataFrame(plants)
    frame["dafor_category"] = frame.dafor.str.lower().map({
        "d": "Dominant", "a": "Abundant", "f": "Frequent", "o": "Occasional", "r": "Rare",
        "dominant": "Dominant", "abundant": "Abundant", "frequent": "Frequent",
        "occasional": "Occasional", "rare": "Rare"})
    frame["location_key"] = frame.location.where(frame.location != "", frame.event_id)
    save_csv(frame, "plant_observations.csv", "cleaned")
    summary = frame.groupby(["group", "site"]).agg(
        observation_rows=("record_id", "size"), recorded_taxon_labels=("taxon", "nunique"),
        recorded_locations=("location_key", "nunique"), geocoded_rows=("latitude", "count"),
        events_referenced=("event_id", "nunique")).reset_index()
    save_csv(summary, "plant_record_summary.csv")
    notes = frame[(frame.target_note != "") | (frame.incidental_note != "")]
    save_csv(notes, "plant_target_notes.csv")
    veg_events = {text(row["eventID"]) for row in records(path, "Sampling Events") if row.get("eventID")}
    for event_id in sorted(set(frame[frame.group == "plants"].event_id) - veg_events):
        issue("plants", "", "eventID", event_id, "Keep occurrence; event crosswalk pending",
              "Identifier absent from vegetation Event Core; suffixes retained")
    return frame, summary


def prepare_incidentals(plants):
    """Keep sightings, signs and notes as observations, never as extra census counts."""
    path = ROOT / "raw/vegetation/event_ipt_VegGroup_v2.xlsx"
    rows = []
    for item in records(path, "Incidentals"):
        event_id = text(item.get("eventID"))
        row = base_record(item, "incidentals", event_id)
        location = text(item.get("What3Words"))
        note = text(item.get("Misc. Notes"))
        if "over North hill" in location:
            row["site"] = "North"
            issue("incidentals", item["source_row"], "site", event_id, "North",
                  "Location explicitly says bird soaring over North hill; observer event was South")
        kind = "sign" if re.search(r"scat|scta|track", note, re.I) else "sighting"
        row.update(taxon_raw=text(item.get("Species")), taxon=canonical(item.get("Species")),
                   common_name=text(item.get("Common Name")), location=location,
                   observation_kind=kind, note=note,
                   latitude=coordinate(item.get("decimalLatitude")),
                   longitude=coordinate(item.get("decimalLongitude")))
        rows.append(row)
    for plant in plants[(plants.incidental_note != "") |
                        plants.target_note.str.contains("common frog", case=False)].itertuples():
        # Do not infer a goose species from an uncertain nest note.
        note = plant.incidental_note or plant.target_note
        taxon = ("Common frog (field note)" if "common frog" in note.lower() else
                 "Aves (unconfirmed nest)" if "nest" in note.lower() else
                 "Unassigned field observation")
        rows.append(dict(record_id="incidental:" + plant.record_id, group="incidentals",
                         event_id=plant.event_id, site=plant.site, date_raw=plant.date_raw,
                         date=plant.date, source_file=plant.source_file,
                         source_sheet=plant.source_sheet, source_row=plant.source_row,
                         taxon_raw=note, taxon=taxon,
                         common_name="Common frog" if "frog" in taxon else
                         "Unidentified nest" if "nest" in taxon else "Field note",
                         location=plant.location, observation_kind="incidental target note",
                         note=note, latitude=plant.latitude, longitude=plant.longitude))
    frame = pd.DataFrame(rows)
    save_csv(frame, "incidental_observations.csv", "cleaned")
    save_csv(frame, "incidental_observations.csv")
    return frame


def prepare_water(plants):
    path = ROOT / "raw/bog/Excel Bog (1).xlsx"
    events = {text(row["eventID"]): row for row in records(path, "Sampling Events")
              if "-INV-" in text(row.get("eventID"))}
    observations = []
    event_id = ""
    for item in records(path, "Associated Occurrences", end_row=16):
        event_id = text(item.get("eventID")) or event_id
        if not item.get("occurrenceID"):
            continue
        row = base_record(item, "water", event_id)
        row.update(taxon_raw=text(item.get("scientificName")), taxon=canonical(item.get("scientificName")),
                   common_name=text(item.get("commonName")), taxon_rank=text(item.get("taxonRank")),
                   quantity=number(item.get("organismQuantity")),
                   status=text(item.get("occurrenceStatus")).lower())
        observations.append(row)
    occurrence_frame = pd.DataFrame(observations)
    site_rows = []
    for event_id, item in events.items():
        occurrence = occurrence_frame[occurrence_frame.event_id == event_id]
        positive = occurrence[occurrence.status == "present"]
        loc = text(item.get("locationID")).lstrip("/")
        linked_plants = plants[(plants.group == "bog_plants") & (plants.location == loc)]
        site_rows.append(dict(event_id=event_id, site=site_from_event(event_id),
                              protocol="Pond dipping" if "-PD-" in event_id else "Kick sampling",
                              location=loc, latitude=coordinate(item.get("decimalLatitude")),
                              longitude=coordinate(item.get("decimalLongitude")),
                              recorded_catch=occurrence.quantity.sum(min_count=1),
                              recorded_taxon_labels=positive.taxon.nunique(),
                              plant_events_matched="|".join(sorted(set(linked_plants.event_id))),
                              paired_plant_rows=len(linked_plants)))
    event_frame = pd.DataFrame(site_rows)
    save_csv(occurrence_frame, "water_occurrences.csv", "cleaned")
    save_csv(event_frame, "water_sites.csv", "cleaned")
    save_csv(event_frame, "water_plant_matches.csv")
    return event_frame, occurrence_frame


def prepare_birds_bats():
    path = (ROOT / "raw/birds_bats/event_ipt_template_v2_example_data (2).xlsx")
    event_pattern = re.compile(r"^(?:BBS-PC-\d{3}-\d+|[NS]S-BBS-AU(?:BI|BA)-[AEM]\d{3}-\d+)$")
    event_rows = {text(row["eventID"]): row for row in records(path, "Sampling Events")
                  if event_pattern.fullmatch(text(row.get("eventID")))}
    occurrences = []
    for item in records(path, "Associated Occurrences"):
        event_id = text(item.get("eventID"))
        if not event_pattern.fullmatch(event_id):
            continue
        raw_status = text(item.get("occurrenceStatus"))
        status = {"1": "present", "0": "absent"}.get(raw_status, "missing")
        row = base_record(item, "birds_bats", event_id)
        protocol = "Point count" if "-PC-" in event_id else (
            "Bat classifier" if "-AUBA-" in event_id else "Bird classifier")
        row.update(protocol=protocol, occurrence_id_original=text(item.get("occurrenceID")),
                   taxon_raw=text(item.get("scientificName")),
                   taxon=normal_name(item, item.get("scientificName"), "birds_bats"),
                   status=status, quantity_original=number(item.get("organismQuantity")))
        occurrences.append(row)
    occurrence_frame = pd.DataFrame(occurrences)
    event_summaries = []
    for event_id in sorted(set(event_rows) | set(occurrence_frame.event_id)):
        subset = occurrence_frame[occurrence_frame.event_id == event_id]
        positive = subset[(subset.status == "present") & (subset.taxon != "")]
        raw = event_rows.get(event_id, {})
        if not raw:
            issue("birds_bats", "", "eventID", event_id, "Inferred event from occurrences",
                  "No matching acoustic Event Core row; location and effort unresolved")
        protocol = "Point count" if "-PC-" in event_id else (
            "Bat classifier" if "-AUBA-" in event_id else "Bird classifier")
        event_state = "positive_identifications" if not positive.empty else (
            "reported_non_detection_of_listed_labels" if (subset.status == "absent").any()
            else "missing_or_unresolved")
        site, point, period = PC_SITES.get(event_id, (site_from_event(event_id), "", ""))
        event_summaries.append(dict(event_id=event_id, site=site, protocol=protocol,
                                    point=point, period=period, event_state=event_state,
                                    positive_taxon_labels=positive.taxon.nunique(),
                                    source_rows=len(subset),
                                    location=text(raw.get("locality")).lstrip("/"),
                                    date_raw=text(raw.get("eventDate")),
                                    time_raw=text(raw.get("eventTime")),
                                    effort_raw=text(raw.get("samplingEffort"))))
    event_frame = pd.DataFrame(event_summaries)
    save_csv(occurrence_frame, "bird_bat_occurrences.csv", "cleaned")
    save_csv(event_frame, "bird_bat_events.csv", "cleaned")
    positives = occurrence_frame[(occurrence_frame.status == "present") & (occurrence_frame.taxon != "")]
    label_summary = positives.groupby(["protocol", "site", "taxon"]).agg(
        events_with_label=("event_id", "nunique"), source_rows=("record_id", "size")).reset_index()
    save_csv(label_summary, "bird_bat_positive_labels.csv")
    save_csv(event_frame.groupby(["protocol", "site", "event_state"]).size().reset_index(
        name="events"), "bird_bat_record_coverage.csv")
    issue("birds_bats", "", "acoustic effort and validation", "Workbook + protocol",
          "Retain labels/status; activity rates and confirmed species pending",
          "Recording inventory, mixed UTC/local clock entries and unverified automated labels")
    return event_frame, occurrence_frame, label_summary


def prepare_mammals():
    path = ROOT / "raw/mammals/event_ipt_MamGroup.xlsx"
    event_rows = records(path, "Sampling Events")
    event_lookup = {text(row["eventID"]): row for row in event_rows}
    observations = []
    for item in records(path, "Associated Occurences"):
        event_id = text(item.get("eventID"))
        if not event_id:
            continue
        row = base_record(item, "mammals", event_id)
        lat = coordinate(item.get("decimalatitude"))
        lon = coordinate(item.get("decimallongitdue"))
        if not in_study_area(lat, lon):
            lat, lon = math.nan, math.nan
        row.update(taxon=canonical(item.get("ScientificName")),
                   occurrence_id_original=text(item.get("occurrenceID")),
                   image_id=text(item.get("ImageID")),
                   timestamp=text(item.get("OccurenceTimeStamp")),
                   per_photo_individuals=number(item.get("QuantityIndividuals")),
                   habitat=text(item.get("HabitatType")), latitude=lat, longitude=lon,
                   camera=text(event_lookup[event_id].get("CameraID")))
        observations.append(row)
    frame = pd.DataFrame(observations)
    for event_id, item in event_lookup.items():
        raw = f"{item.get('decimalLatitude')}, {item.get('decimalLongitude')}"
        if site_from_event(event_id) == "North":
            action = "Use consistent valid occurrence coordinates for North cameras"
        else:
            action = "Exclude South camera location from spatial overlays pending confirmation"
        issue("mammals", item["source_row"], "event coordinates", raw, action,
              "Event latitude/longitude columns reversed; South also has longitude sign/site discrepancy")
    save_csv(frame, "mammal_photo_records.csv", "cleaned")
    summary = frame.groupby(["site", "camera", "taxon"]).agg(
        photo_rows=("record_id", "size"), dates_with_records=("event_id", "nunique"),
        max_in_one_photo=("per_photo_individuals", "max")).reset_index()
    save_csv(summary, "mammal_record_summary.csv")
    save_csv(pd.DataFrame(event_rows), "mammal_event_source_values.csv", "cleaned")
    return frame, summary


def match_resources(insect_events, insect_occurrences, plants):
    resources = []
    for row in insect_occurrences[insect_occurrences.taxon == "Denticucullus pygmina"].itertuples():
        trap = insect_events[insect_events.event_id == row.event_id].iloc[0]
        candidates = plants[(plants.site == row.site) & plants.taxon.str.startswith("Carex ")]
        for plant in candidates.itertuples():
            resources.append(dict(moth_record_id=row.record_id, moth_event_id=row.event_id,
                                  site=row.site, moth_count=row.quantity,
                                  plant_record_id=plant.record_id, plant_taxon=plant.taxon,
                                  plant_event_id=plant.event_id, plant_location=plant.location,
                                  plant_habitat=plant.habitat, plant_dafor=plant.dafor,
                                  plant_latitude=plant.latitude, plant_longitude=plant.longitude,
                                  trap_latitude=trap.latitude, trap_longitude=trap.longitude,
                                  distance_m=distance_m(trap.latitude, trap.longitude,
                                                        plant.latitude, plant.longitude),
                                  evidence="Recorded adult + recorded potential host; breeding source unconfirmed",
                                  reference="https://www.ukmoths.org.uk/species/denticucullus-pygmina/"))
    result = pd.DataFrame(resources)
    save_csv(result, "small_wainscot_resource_matches.csv")
    return result


def build_event_inventory(insects, birds):
    """One stable key per group/event; retain source effort and unresolved dates."""
    selected = [
        ("insects", (ROOT / "raw/insects/Insect (Non-Aquatic Invertebrate Group)/COMBINED INSECT DATA COPY.xlsx")),
        ("vegetation", ROOT / "raw/vegetation/event_ipt_VegGroup_v2.xlsx"),
        ("bog_water", ROOT / "raw/bog/Excel Bog (1).xlsx"),
        ("birds_bats", (ROOT / "raw/birds_bats/event_ipt_template_v2_example_data (2).xlsx")),
        ("mammals", ROOT / "raw/mammals/event_ipt_MamGroup.xlsx"),
    ]
    rows = []
    bird_lookup = birds.set_index("event_id")
    insect_lookup = insects.set_index("event_id")
    for group, path in selected:
        for item in records(path, "Sampling Events"):
            event_id = text(item.get("eventID"))
            if not event_id or (group == "birds_bats" and event_id not in bird_lookup.index):
                continue
            row = base_record(item, group, event_id)
            row.update(protocol_raw=text(item.get("samplingProtocol")),
                       effort_raw=text(item.get("samplingEffort", item.get("Sampling Effort"))),
                       sample_size_raw=text(item.get("sampleSizeValue", item.get("SampleSizeValue"))),
                       sample_unit_raw=text(item.get("sampleSizeUnit", item.get("SampleSizeUnit"))),
                       location_raw=text(item.get("locality", item.get("locationID", item.get("locationID (which hill)")))),
                       time_raw=text(item.get("eventTime", item.get("Timing"))),
                       latitude_raw=text(item.get("decimalLatitude")),
                       longitude_raw=text(item.get("decimalLongitude")),
                       provenance="Source Event Core", metadata_status="As recorded")
            if group == "birds_bats":
                row["site"] = bird_lookup.loc[event_id, "site"]
                if row["date"] and not row["date"].startswith("2026-"):
                    row["metadata_status"] = "Source year outside confirmed trip; date not used for rates"
                    issue(group, item["source_row"], "eventDate", row["date_raw"],
                          "Retain source year; do not calculate activity rate",
                          "Acoustic date requires recording inventory confirmation")
            if group == "insects":
                row["protocol_analysis"] = insect_lookup.loc[event_id, "protocol"]
                if row["protocol_analysis"] == "Branch beating":
                    row["metadata_status"] = "Woodland protocol refined from v4; raw generic sweep label retained"
            rows.append(row)
    keys = {(row["group"], row["event_id"]) for row in rows}
    for group, frame in [("insects", insects), ("birds_bats", birds)]:
        for event in frame.itertuples():
            if (group, event.event_id) not in keys:
                rows.append(dict(record_id=f"{group}:inferred:{event.event_id}", group=group,
                                 event_id=event.event_id, site=event.site,
                                 date=getattr(event, "date", ""),
                                 protocol_analysis=event.protocol,
                                 provenance="Inferred from associated occurrences",
                                 metadata_status="Incomplete Event Core; see quality log"))
    result = pd.DataFrame(rows)
    save_csv(result, "event_inventory.csv", "cleaned")
    save_csv(result.groupby(["group", "site", "provenance"]).size().reset_index(name="events"),
             "event_inventory_summary.csv")
    return result


def make_figures(insect_events, insect_summary, plants, water_events, water_occurrences,
                 bird_events, bird_occurrences, resources):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "savefig.dpi": 180})
    colours = {"North": "#367a74", "South": "#c38149"}
    habitats = ["Bracken", "Acid grassland", "Heathland", "Scrub", "Woodland", "Bog"]
    terrestrial = insect_events[insect_events.protocol != "Moth trap"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), sharey=True)
    for ax, column, title in zip(axes, ["caught_total", "caught_other"],
                                 ["All recorded catches", "Ticks shown separately"]):
        for offset, site in [(-0.16, "North"), (0.16, "South")]:
            for position, habitat in enumerate(habitats):
                subset = terrestrial[(terrestrial.site == site) & (terrestrial.habitat == habitat)]
                if subset.empty:
                    continue
                jitter = np.linspace(-0.08, 0.08, len(subset))
                ax.scatter(position + offset + jitter, subset[column], s=19,
                           color=colours[site], alpha=0.7)
                ax.plot([position + offset - 0.11, position + offset + 0.11],
                        [subset[column].mean()] * 2, color=colours[site], linewidth=2.5)
        ax.set_xticks(range(len(habitats)), habitats, rotation=30, ha="right")
        ax.set_title(title)
        ax.grid(axis="y", alpha=0.15)
    axes[0].set_ylabel("Individuals recorded per sampling point")
    for site, colour in colours.items():
        axes[1].scatter([], [], color=colour, label=site)
    axes[1].legend(frameon=False)
    fig.text(0.01, 0.01, "Points = samples; lines = means. Woodland used branch beating. Bog sweep = one North point.", fontsize=8)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(ROOT / "figures/insect_catch_by_habitat.png")
    plt.close(fig)

    water_positive = water_occurrences[water_occurrences.status == "present"]
    matrix = water_positive.pivot_table(index="event_id", columns="taxon", values="quantity", aggfunc="sum")
    matrix = matrix.reindex(water_events.event_id).fillna(0)
    fig, ax = plt.subplots(figsize=(9, 5))
    im = ax.imshow(matrix, cmap="YlGnBu", aspect="auto", vmin=0)
    ax.set_xticks(range(len(matrix.columns)), matrix.columns, rotation=40, ha="right")
    ax.set_yticks(range(len(matrix)), [v.replace("-INV-", " ") for v in matrix.index])
    for y in range(len(matrix)):
        for x in range(len(matrix.columns)):
            value = matrix.iloc[y, x]
            if value:
                ax.text(x, y, int(value), ha="center", va="center", color="white" if value > 3 else "black")
    ax.set_title("Aquatic records by sampled site")
    fig.colorbar(im, ax=ax, label="Recorded individuals")
    fig.text(0.01, 0.01, "Labels preserve mixed identification ranks. Nine pond sites and two kick sites are distinct protocols.", fontsize=8)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(ROOT / "figures/aquatic_site_records.png")
    plt.close(fig)

    pc = bird_events[bird_events.protocol == "Point count"]
    fig, ax = plt.subplots(figsize=(7, 4))
    for site in ["North", "South"]:
        for point, subset in pc[pc.site == site].groupby("point"):
            subset = subset.set_index("period").reindex(["AM", "PM"])
            ax.plot([0, 1], subset.positive_taxon_labels, "o-", color=colours[site], alpha=0.8)
            label_offset = 7 if point == "S2" else -7 if point == "S3" else 0
            ax.annotate(point, (1, subset.iloc[1].positive_taxon_labels), xytext=(7, label_offset),
                        textcoords="offset points", va="center")
    ax.set_xticks([0, 1], ["Morning visit", "Afternoon visit"])
    ax.set_ylabel("Recorded taxon labels after spelling crosswalk")
    ax.set_title("Repeated bird point counts")
    ax.set_xlim(-0.1, 1.2)
    fig.text(0.01, 0.01, "Same six points, two visits each. Different dates and conditions remain part of the interpretation.", fontsize=8)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(ROOT / "figures/bird_point_count_visits.png")
    plt.close(fig)

    # The published PDF contains explicit geospatial control points. They are
    # used only to position source observations on this South map, not to infer
    # new habitat boundaries, flight paths, or habitat areas.
    pdf = fitz.open(ROOT / "raw/vegetation/Figs/Method map 1.pdf")
    page = pdf[0]
    pix = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5))
    image = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    geo = np.array([[55.70054, -5.2913], [55.69231, -5.29074],
                    [55.69281, -5.26737], [55.70104, -5.26793]])
    pixels = np.array([[36, 54], [36, 504], [756, 504], [756, 54]]) * 1.5
    transform, _, _, _ = np.linalg.lstsq(np.column_stack([geo, np.ones(4)]), pixels, rcond=None)
    fig, ax = plt.subplots(figsize=(11, 8.5))
    ax.imshow(image)
    resource_locations = resources.drop_duplicates(["plant_latitude", "plant_longitude"])
    for row in resource_locations.itertuples():
        if math.isfinite(row.plant_latitude):
            xy = np.array([row.plant_latitude, row.plant_longitude, 1]) @ transform
            ax.scatter(*xy, s=110, facecolor="#f9f29c", edgecolor="#222222", linewidth=1.2, zorder=5)
    traps = insect_events[(insect_events.site == "South") & (insect_events.protocol == "Moth trap")]
    for row in traps.itertuples():
        xy = np.array([row.latitude, row.longitude, 1]) @ transform
        ax.scatter(*xy, s=150, marker="*", color="#522b79", edgecolor="white", linewidth=1, zorder=6)
        ax.annotate("South moth trap", xy, xytext=(-105, -35), textcoords="offset points",
                    arrowprops=dict(arrowstyle="-", color="#522b79", linewidth=1),
                    fontsize=10, color="#522b79", bbox=dict(facecolor="white", alpha=0.9, edgecolor="none"))
    ax.scatter([], [], s=90, facecolor="#f9f29c", edgecolor="#222222", label="Recorded Carex flacca locations")
    ax.scatter([], [], s=120, marker="*", color="#522b79", label="Moth trap, Small Wainscot recorded")
    ax.legend(loc="lower left", framealpha=1, fontsize=9)
    ax.set_axis_off()
    ax.set_title("Potential larval resource records around the South moth trap", pad=8)
    fig.text(0.02, 0.025, "Source map: Xiuh Merchant, SharePoint export dated 28 Nov 2026; basemap credits retained.\n"
             "Overlay uses the PDF's geospatial control points. Candidate host records do not establish the breeding source.", fontsize=8)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(ROOT / "figures/small_wainscot_resource_context.png")
    plt.close(fig)


def main():
    warnings.filterwarnings("ignore", message="Unknown extension is not supported")
    insect_events, insect_occurrences, insect_summary = prepare_insects()
    plants, plant_summary = prepare_plants()
    incidentals = prepare_incidentals(plants)
    water_events, water_occurrences = prepare_water(plants)
    bird_events, bird_occurrences, bird_labels = prepare_birds_bats()
    mammals, mammal_summary = prepare_mammals()
    resources = match_resources(insect_events, insect_occurrences, plants)
    inventory = build_event_inventory(insect_events, bird_events)
    make_figures(insect_events, insect_summary, plants, water_events, water_occurrences,
                 bird_events, bird_occurrences, resources)
    save_csv(pd.DataFrame(ISSUES), "data_quality_actions.csv", "audit")
    save_csv(pd.DataFrame([dict(original=k, analysis_label=v) for k, v in ALIASES.items()]),
             "name_crosswalk.csv", "audit")
    result = {
        "insect_sampling_points": len(insect_events[insect_events.protocol != "Moth trap"]),
        "insect_event_core_rows": int((insect_events.event_metadata_source == "Event Core").sum()),
        "insect_inferred_event_rows": int((insect_events.event_metadata_source != "Event Core").sum()),
        "plant_observation_rows": len(plants), "aquatic_sites": len(water_events),
        "incidental_observation_rows": len(incidentals),
        "event_inventory_rows": len(inventory),
        "pond_sites_with_exact_plant_location_match": int(((water_events.protocol == "Pond dipping") &
                                                           (water_events.paired_plant_rows > 0)).sum()),
        "kick_sites_with_exact_plant_location_match": int(((water_events.protocol == "Kick sampling") &
                                                           (water_events.paired_plant_rows > 0)).sum()),
        "bird_point_count_visits": int((bird_events.protocol == "Point count").sum()),
        "mammal_photo_rows": len(mammals), "mammal_recorded_taxa": sorted(set(mammals.taxon)),
        "carex_resource_rows": len(resources),
        "nearest_carex_record_m": float(resources.distance_m.min()),
        "quality_action_rows": len(ISSUES),
    }
    (ROOT / "tables/analysis_summary.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
