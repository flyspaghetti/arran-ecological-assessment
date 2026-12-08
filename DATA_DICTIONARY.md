# Data dictionary

## Files and units

`metadata/file_catalogue.csv` lists each generated CSV, its row and column
counts, recording unit, generator and access category. Key analytical files are:

| File | One row represents |
|---|---|
| `cleaned/insect_events.csv` | One daytime sampling point or one light-trap event |
| `cleaned/insect_occurrences.csv` | One original invertebrate observation row |
| `cleaned/plant_observations.csv` | One original row containing a plant name, including bog-group vegetation |
| `cleaned/habitat_only_observations.csv` | A habitat observation whose original row has no plant name |
| `cleaned/bird_bat_events.csv` | One point-count visit or acoustic processing event, including explicitly marked inferred events |
| `cleaned/bird_bat_occurrences.csv` | One supplied bird/bat observation or classifier-result row |
| `cleaned/water_sites.csv` | One pond/stream sampling site, with supplied repetitions pooled |
| `cleaned/water_occurrences.csv` | One aquatic result row, at its supplied identification level |
| `cleaned/mammal_photo_records.csv` | One camera-plus-image reference |
| `tables/phase1_record_positions.csv` | One distinct local habitat-observation coordinate, grouped by hillside |
| `tables/target_note_registry.csv` | One location with target notes and links to original records |
| `tables/parcel_designation_intersections.csv` | One candidate site × reference layer × inventory category |
| `analysis/resource_links/tables/published_host_records_for_trap_labels.csv` | One published moth/food-plant association and source row |
| `analysis/site_comparison/tables/host_links_within_candidate_parcels.csv` | One published host association matched to a same-hillside field plant record inside its site boundary |
| `analysis/management/tables/pressure_resource_positions.csv` | One location with a rhododendron species row or genus-level target note |
| `analysis/management/tables/south_map_unit_review.csv` | One recovered provisional South source-map polygon with review |
| `cleaned/dwc_event.csv`, `dwc_occurrence.csv` | Linked sampling-event and occurrence exports using Darwin Core field names |

## Common identifiers, dates and provenance

| Field | Definition |
|---|---|
| `record_id` | Stable analysis record ID derived from the source group, worksheet and row; unique within the corresponding cleaned observation table |
| `event_id` | Sampling/processing event used to join observations; group-specific IDs retain the original event structure |
| `event_id_original`, `occurrence_id_original` | Original source-cell identifier, retained where available |
| `source_file`, `source_sheet`, `source_row` | Relative original workbook path, original worksheet name and 1-based Excel row number |
| `source_record_ids`, `all_local_plant_record_ids` | Pipe-separated original analysis IDs contributing to an aggregate location |
| `group` | Survey/source group: plants, bog plants, invertebrates, water, birds/bats or mammals |
| `site` | Original North/South assignment from source prefixes, protocol or location; it is distinct from the geometric inside/outside check |
| `date_raw` | Original supplied date text/value |
| `date` | Analysis date in ISO format where resolved; changes are documented in the quality-action table |
| `date_relation` | Historical record's relationship to the fieldwork start, 2026-09-13, accounting for available date interval |
| `date_end` | End of a source date interval, where present |
| `time_raw`, `effort_raw` | Original recording-time or effort description; retained as source text |
| `event_metadata_source` | Whether event details came from the original Event Core or were inferred from observations |
| `source_rows` | Number of original observation rows contributing to an event summary |
| `eventID`, `occurrenceID` | Group-prefixed identifiers in the Darwin Core term exports; every exported occurrence links to an exported event |

## Identification, quantities and sampling

| Field | Definition and units |
|---|---|
| `taxon_raw` | Original identification text |
| `taxon` | Analysis label after the explicit spelling/synonym crosswalk; supplied identification precision is retained |
| `taxon_rank` | Identification rank supplied by the source, where available |
| `common_name` | Common name supplied in the original record |
| `protocol`, `protocol_raw` | Analysis sampling method and original source description; woodland branch beating remains distinct from sweep-netting |
| `quantity`, `recorded_catch` | Supplied individual count for the relevant catch record/site; interpreted within its protocol |
| `quantity_original` | Original source quantity retained in the bird/bat table; classifier labels are summarised using result status |
| `status` | Source-result state, including present, absent and missing/unresolved |
| `event_state` | Event-level positive identifications, reported non-detection of listed labels, or missing/unresolved processing |
| `effort_actions` | Recorded sweep/beat actions per invertebrate point; nominal effort is retained despite session-weather context |
| `caught_total`, `caught_ticks`, `caught_other` | Total individuals, ticks, and total minus ticks at a sampling point/event |
| `sample_points` | Number of sampling points in a site/habitat/protocol summary |
| `mean_caught`, `mean_other` | Arithmetic mean catch per point, with all taxa or after subtracting ticks |
| `recorded_labels`, `recorded_taxon_labels` | Count of distinct supplied identification labels in the defined sampling unit |
| `positive_taxon_labels` | Distinct positively recorded labels in a bird visit or acoustic event |
| `point`, `period` | Bird point-count station and AM/PM visit period |
| `camera`, `image_id`, `timestamp` | Original camera, image reference and associated timestamp |
| `per_photo_individuals` | Individual count recorded in a photo; repeated images retain their source identity |
| `dafor`, `dafor_category` | Source abundance description and harmonised Dominant/Abundant/Frequent/Occasional/Rare category; ordinal, with no percentage conversion |

## Habitat, coordinates and spatial calculations

| Field | Definition and units |
|---|---|
| `habitat`, `field_habitat`, `field_habitats` | Source habitat descriptions; combined fields retain all contributing descriptions |
| `habitat_code`, `source_codes` | Original Phase I habitat codes, retained alongside descriptions |
| `target_note`, `note`, `incidental_note` | Supplied ecological observations in free text |
| `target_note_id` | Stable target-note location identifier used in the habitat map |
| `shown_on_figure` | Whether the target-note label was selected for the map display |
| `category` | Broad habitat group derived from source codes/descriptions, including mixed/boundary and review classes |
| `location`, `location_labels`, `plant_location` | Original what3words/location text, or combined source-location labels |
| `location_key` | Location text used for grouping; an event ID is retained as fallback when source location is missing |
| `latitude`, `longitude` | WGS84 decimal degrees; east/north positive and west/south negative; missing/unusable coordinates blank |
| `easting`, `northing` | British National Grid coordinates, EPSG:27700, metres |
| `inside_named_parcel` | Whether the recorded point is covered by the original KML polygon named by its site assignment |
| `parcel_area_ha`, `intersection_ha` | Candidate-site area and reference-layer intersection area, in hectares calculated in EPSG:27700 |
| `intersection_percent` | 100 × intersection area / candidate-site area |
| `layer`, `reference_name`, `site_code` | Reference dataset/designated-site name and original identifier |
| `distance_to_named_parcel_m`, `minimum_distance_m` | Shortest metric distance to the named parcel or reference geometry, according to file |
| `distance_to_parcel_boundary_m`, `sssi_boundary_distance_m` | Shortest distance to the relevant polygon boundary, metres |
| `distance_m` | In the moth-resource table, spherical distance between supplied WGS84 positions; in ATI tables, local projected distance as identified by file |
| `within_30m_parcel_boundary` | Screening flag for a point within 30 m of a parcel boundary |
| `unit_id`, `source_label` | Recovered South polygon identifier and habitat class in the original map legend |
| `field_positions` | Count of field-observation coordinates falling within the recovered polygon |
| `review_status`, `review_action` | Explicitly reviewed map interpretation and recommended check; text values are encoded judgments |

## Resource matching and shared locations

| Field | Definition |
|---|---|
| `moth_label`, `lookup_name` | Original trap identification and name used to search published host data |
| `trap_event`, `trap_record_id`, `trap_source_row` | Original light-trap event, observation ID and source row |
| `plant_record_id`, `plant_label`, `plant_group`, `plant_dafor` | Matched field plant record, analysis identification, source group and ordinal abundance |
| `plant_source_file`, `plant_source_sheet`, `plant_source_row` | Original workbook location of the matched plant observation |
| `published_host_label`, `host_label` | Food-plant name in the published association source |
| `match_level` | Exact species-name match, published genus containing the field species, or field identification available only to genus |
| `host_source`, `host_source_doi`, `host_source_file`, `host_source_row` | Published association dataset and exact source table row |
| `original_reference` | Original DBIF bibliographic reference supplied for the association |
| `pressure_position_id` | Stable consolidated rhododendron location ID |
| `identification` | Species row or genus-level target note, retained separately |
| `rhododendron_record_ids`, `note_record_ids` | Original plant and note records used to identify the pressure location |
| `rhododendron_dafor` | Ordinal abundance recorded on the relevant rhododendron row |
| `co_recorded_native_woody_taxa`, `candidate_host_plant_taxa`, `candidate_moth_labels` | Distinct labels joined at the supplied pressure coordinate |
| `exact_coordinate_water_events` | Aquatic event IDs with exactly matching supplied latitude and longitude |
| `source_mapped_units` | Provisional South source-map polygon IDs containing that location |
| `paired_plant_rows`, `plant_events_matched` | Bog-plant row count and plant event IDs joined by the exact supplied location text in the initial water table; later coordinate joins are identified separately |

## Historical records, assessment tables and missing values

NBN retains `nbn_uuid`, original `occurrence_id_original`, `data_resource_uid`,
provider/dataset attribution, source `license`, verification status,
`coordinate_uncertainty_m`, `sensitive_source_flag`, and spatial-scope fields.
Source zero/absent uncertainty is treated as unknown; a positive supplied
uncertainty radius is compared with the parcel boundary. ATI retains original
tree IDs, status fields and the Woodland Trust attribution.

Management files use `scenario_id`, `site`, and `strategy_id` to identify the
two sites and three common options. `expected_effect`, `significance_judgment`,
`assumptions`, `monitoring_result`, `review_action` and related text fields
contain reviewed ecological interpretation. Their source references and scope
are recorded in the same tables.

Blank cells indicate an unavailable/not-applicable source value, as defined by
the file and status fields. Counts of zero represent recorded zeros only where
the protocol/source supplies them. An unsampled habitat remains identifiable
by sampling coverage, not as an invented zero-catch event. Pipe-separated
lists combine source identifiers or labels; empty lists are blank.

For the original Chinese field definitions, see
`metadata/original_field_dictionary_zh.md`. Processing changes and their reasons
are recorded in `audit/data_quality_actions.csv`.
