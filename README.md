# Suzuran resources

Deterministic name, ID and stage mappings for Suzuran and Hikari, with optional
MAA tile projection data. Releases are published only by manual workflow dispatch.

Generate from fixed upstream checkouts:

```sh
python tools/generate.py --source-root /path/to/ArknightsGamedata --all-servers --tile-source-root /path/to/MaaResource --output-dir dist
python tools/validate.py dist
python -m unittest discover -s tests -v
```

The source commits default to each checkout's `HEAD`. Exported source directories
require explicit full `--source-commit` and `--tile-source-commit` values. Omitting
the tile source produces a bundle containing only the original mappings.

The game-data source is
[ArknightsAssets/ArknightsGamedata](https://github.com/ArknightsAssets/ArknightsGamedata).
Supported server IDs are `cn`, `en`, `jp`, `kr`, and `tw`. `bili` and `bilibili`
are aliases for `cn`: generation always reads `cn`, never the separate upstream
`bili` directory. Each server uses its own names, characters and released stages;
missing server tables fail generation instead of falling back to CN.

The release workflow uses `--all-servers` to generate one bundle per server. To generate a single-server bundle,
omit that flag and pass, for example, `--server en` (default: `cn`). Table paths
are `<server>/gamedata/excel/{character_table,char_patch_table,stage_table}.json`.
Single-server generation also accepts a server directory or an excel directory
directly.

Output filenames include the server suffix except for CN (including Bilibili):

| Server | Resources | Manifest |
| --- | --- | --- |
| CN / Bilibili | `resources.json` | `manifest.json` |
| EN | `resources-en.json` | `manifest-en.json` |
| JP | `resources-jp.json` | `manifest-jp.json` |
| KR | `resources-kr.json` | `manifest-kr.json` |
| TW | `resources-tw.json` | `manifest-tw.json` |

`python tools/validate.py dist` validates all server bundles in the directory,
including their shared release identity when generated together.

## Resource format

`resources.json` retains `schemaVersion: 1`, `sourceCommit`, `cards` and `stages`.
New bundles identify their mappings with `server`, a canonical server ID.
Server-aware clients normalize `bili` and `bilibili` to `cn`, download the matching
manifest, and load the resource URL it specifies. Old bundles without `server`
are CN bundles.

The optional `tileSourceCommit` and `tileMaps` fields must appear together.
Each bundle includes the same MAA tile geometry when requested; its presence does
not mean a stage is released on that server. Use the bundle's `stages` for stage
availability.
`sourceCommit` identifies ArknightsGamedata; `tileSourceCommit` identifies
MaaResource. Both are complete lowercase Git commit hashes.

Each tile map contains `stageId`, lowercase `levelId`, positive integer `width`
and `height`, `view`, and `heightTypes`. `view` contains the normal and side camera
positions, in that order; each is a vector of three finite numbers. `heightTypes`
contains `width * height` integers in top-row-first order, indexed by
`y * width + x` in MAA coordinates. Ground is `0`, highland is `1`. Dimensions are
limited to 4,096 and a map to 1,048,576 tiles. Maps are sorted by unique `stageId`;
different stages may share a `levelId` and must not be merged on that basis.
Buildability and current game state are deliberately absent from projection data.

Map records come from `resource/Arknights-Tile-Pos/overview.json` and its named
files. Identities and dimensions must agree. Invalid input aborts generation;
the generator does not substitute camera positions or silently skip bad maps.

Old clients ignore the optional fields. New clients must continue loading old
bundles and report unavailable projection data only when a pixel action needs it.
The complete resource file may not exceed the Android downloader's 32 MiB limit.

## Release identity and provenance

Each manifest retains schema version 1 and the existing download fields. It
adds `tileSourceCommit` when tile data is present. Its `sha256` and
`resourceVersion` are the SHA-256 of its exact resource file bytes;
`resourceVersion` is not embedded in those bytes. Non-CN manifests also identify
their `server`. When generated with `--all-servers`, every manifest contains
`serverVersions` (the five server resource hashes) and `releaseVersion` (the
SHA-256 of that map serialized with the generator's canonical JSON format).
The release tag is `maa-<releaseVersion>`, so a change to any server produces a
new immutable release. Single-server generation uses `maa-<resourceVersion>`.
The stable discovery URLs are `releases/latest/download/manifest.json` for CN
and `releases/latest/download/manifest-<server>.json` for the other servers.

The workflow resolves both requested upstream refs to commits, generates all five
servers twice, compares every asset and validates all manifests before publication. Existing releases
are reused only when all published assets match; assets are never replaced.
Previously published `maa-<game-data-commit>` releases remain untouched. Release
notes link both upstream commits and the generator commit. Source attribution and
the MaaResource licence are included as release assets; see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
