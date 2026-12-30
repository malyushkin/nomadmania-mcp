# Changelog

All notable changes to `nomadmania-mcp` are documented here. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versioning follows [SemVer](https://semver.org/).

## [0.12.1]

### Fixed

- `nm-collection-export`: regions that start on the same day keep one order. NomadMania returns them shuffled, so the
  output changed from run to run with nothing new in it.

## [0.12.0]

### Changed

- `nm-collection-export` knows every country on NomadMania. It knew only the 40 its author had visited and stopped with
  an error on any other. The parts of Lesotho, Antarctica and Somaliland count as one country each.

### Removed

- `nm-collection-export`: `part`, the part of the world. Nothing read it.

## [0.11.0]

### Added

- `nm-collection-export`: `visits`, which trips to the region the visits of each year were. Several legs of one trip are
  one visit.

## [0.10.0]

### Added

- `nm-collection-export`: `years`, the numbers of the regions visited in each year, repeat visits included. A stay over
  New Year counts in both years.

## [0.9.0]

### Added

- `regions_at`: the NomadMania region under each of up to 200 points, with id, name, country and the visited flag. It
  reads the regions layer at z10, the deepest zoom it serves, once per tile. Built for a phone track: which regions a
  trip's stops and nights fell in.

## [0.8.0]

### Changed

- `save_trip` preview: `regions_added`/`regions_removed` are now `legs_regions_added`/`legs_regions_removed`. They were
  always the diff of the trip's legs, not score gain: on create every leg is "added", visited or not (#3).

### Added

- `save_trip` preview: `new_for_you`, the regions of visit legs you have not visited yet (transit does not count), and
  `warnings` for legs dated after today: NomadMania counts a leg's region only once the leg has started (seen
  2026-11-15 and 2026-12-04).
- Agent skill rule 8: report `new_for_you`, not the leg diff, and pass on the warnings.

## [0.7.0]

### Added

- `nm-collection-export` command: prints every visited region with the date of its first visit (transit legs and
  future trips don't count), numbered, with the running country count, ISO flag code and part of the world, as JSON.
  Read-only. Regions marked visited without a dated trip leg are listed on stderr. Feeds the collection page on
  grav.maliushkin.me.

## [0.6.0]

### Added

- Claude Code plugin: `.claude-plugin/` makes the repo a one-plugin marketplace. The plugin asks for the token, starts
  the server with `uvx` from git and loads `skills/nomadmania`, the agent rules for writes, series rules and empty-tile
  warnings.
- Install without cloning: `uvx --from git+https://github.com/malyushkin/nomadmania-mcp nomadmania-mcp`, plus Cursor
  and VS Code install links in the README.
- GitHub Actions workflow running the tests.
- Standalone public repo with synthetic test fixtures, Apache-2.0 license, logo and social preview image.

## [0.5.0]

### Added

- `save_trip(title, legs, trip_id, confirm)`: edit a trip's name and legs (region, dates, transit) or create a new
  trip, the way the site's trip form saves it. Preview shows before/after, regions added/removed and overlapping
  trips; after the write the trip is found again by content. No delete.

### Fixed

- README version badge (was left at 0.3.1 in 0.4.0).

## [0.4.0]

### Added

- `series_items(series_id, query)`: a series' objects from its catalogue, including those with no map pin (Borders
  country pairs), with `ticked` and, for two-state objects, `other_crossing`.

### Changed

- `tick_series_item`: `lat`/`lon` are optional for objects found with `series_items`; Borders is writable;
  `other_crossing=true` ticks a pair's second box ("other border crossing between same countries").

## [0.3.1]

### Changed

- Tool descriptions say "the user" instead of a name, so the server reads right for any account.

## [0.3.0]

### Added

- `trips_for_year(year)`: a year's NomadMania trips, newest first, each with legs (region, country, dates, quality)
  in route order. Read live, one request per trip.

## [0.2.0]

### Added

- `series_rules(series_id)`: the series description as plain text, read live, so visit rules come from NomadMania
  instead of a direct-client script.

## [0.1.0]

### Added

- `profile_summary`, `list_series`, `series_near`, `unvisited_regions_near`, `tick_series_item` (`confirm=true`).
- wanderfill pinned at `d08c03ed8e0509afc9c788e2b5dbdcc9a23b13de`.
