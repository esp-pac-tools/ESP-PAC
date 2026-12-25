# Normal package (.pac) — format 1.0

A .pac file is a ZIP archive. The existing unencrypted package format is retained.

| Entry | Description |
|---|---|
| manifest.json | UTF-8 JSON; format_version, project_name, target_chip, idf_version, build_date, package_date; additional metadata may be present |
| flasher_args.json | UTF-8 JSON; flash_files maps flash offsets such as "0x1000" to BIN filenames within the ZIP. flash_settings can specify flash_mode, flash_freq and flash_size. ESP-IDF build metadata is retained. |
| firmware BIN files | Paths referenced by flash_files; relative paths, with forward slashes |
| readme.txt | Optional UTF-8 instructions; displayed by PACBURN, not flashed |

Example flash settings:
```json
{
  "flash_files": {"0x1000": "bootloader.bin", "0x10000": "app.bin"},
  "flash_settings": {"flash_mode": "dio", "flash_freq": "40m", "flash_size": "4MB"}
}
```
Illustrative only: addresses and files must match the actual build.

PACBURN checks required entries, safe paths, duplicate names, size limits, offset alignment, overlapping write ranges and known target chip. It uses the identified device and esptool's write/verify functions. Arduino and MicroPython use DIO/40 MHz by default; ESP-IDF uses package settings. User flash-mode/frequency overrides are temporary.

.pac does not provide cryptographic source authentication or protection against deliberate repackaging. ZIP checks detect corruption, not authenticity. The firmware remains subject to its own license.
