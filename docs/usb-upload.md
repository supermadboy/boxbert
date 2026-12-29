# MP3 per USB auf Boxbert laden

Der normale Player mit Firmwarekennung `boxbert-v1-commissioning-20261229-usbupload1` oder neuer enthält einen **Upload über die USB-Datenleitung**. Boxbert bleibt gleichzeitig Player; das Rechner-WLAN muss nicht gewechselt werden. USB erscheint weiterhin als serielle Schnittstelle, nicht als SD-Laufwerk. Für den USB-Upload sind weder Boxbert-Passwort noch Handy nötig. Das ist physischer Wartungszugriff: nur an einen vertrauenswürdigen Rechner anschließen.

## Benutzung (Linux)

1. Die USB-Upload-Firmware muss installiert sein. Ältere Builds, auch `awports1`, beantworten `--info` nicht. [Build-/Flash-Regeln](dev-setup.md) einhalten: laufenden Stand feststellen, bei aktivem Player **NFC=3/parked** bestätigen, dann nur den verifizierten neuen Build flashen. Kein Full-Erase. Der Build-Befehl ist `python3 tools/firmware/build.py`.
2. USB-Datenkabel dranlassen, Tags entfernen, Wiedergabe beenden bzw. auslaufen lassen und alle anderen seriellen Leser/Uploader schließen. Keine SD-Karte im laufenden Betrieb ziehen.
3. Vom Repo aus ausführen:

   ```sh
   python3 tools/firmware/usb-upload.py --info
   python3 tools/firmware/usb-upload.py assets/sounds/tier-vogel.mp3
   # Für andere MP3s optional: --category musik
   ```

   `--info` fragt Protokollversion, Buildkennung, SD/Konfiguration, Wiedergabe, Uploadstatus und den ESP-Resetgrund des laufenden Boots ab; es schreibt nichts. Der Standard-Port ist der bekannte Boxbert-USB-by-id-Pfad. Für ein anderes Feather `--port /dev/serial/by-id/...` angeben.
4. Erst eine bestätigte Commit-Antwort mit Dateipfad und Größe bedeutet Erfolg. Danach kann die Datei über die vorhandene App aus der Dateiliste bei niedriger Lautstärke abgespielt werden. Der Uploader spielt selbst nichts, ändert keine Lautstärke und belegt weder Tasten noch Tags. Die bestehende Zuordnung und `pups01.mp3` bleiben unangetastet.

Nur flache ASCII-MP3-Namen (5–64 Zeichen, max. 16 MiB), eine Datei pro Aufruf. Ohne `--category` wird `sounds` eingetragen. Vorhandene Dateien werden **nicht** überschrieben. Bei USB-Unterbrechung wird nichts automatisch erneut gesendet: einen aktiven Transfer auslaufen lassen (30 s ohne gültigen Transferbefehl) und bei unklarem Commit die Dateiliste prüfen. Ein Commit, dessen Antwort verloren ging, kann bereits gespeichert sein. Ist die Wiederholung nicht möglich, erst den angezeigten Fehler klären; keine vorhandenen Dateien löschen.

## Umsetzung und Tests

- Wartungsframes `@BBU1 <JSON>\n` auf USB-CDC, 115200 auf Hostseite; Antwort als reine JSON-Zeile mit derselben RPC-ID (kein Antwortpräfix). JSON-Teil maximal 640 Byte, keine allgemeine USB-RPC-Schnittstelle. Erlaubt: `usbInfo`, `uploadBegin`, `uploadChunk`, `uploadCommit`, `uploadAbort`; keine Zuordnungs-, Settings-, Playback- oder Passwortoperation über diesen neuen Kanal. Reservierte Frames fallen nicht in den bestehenden USB-Textparser zurück.
- Der Upload nutzt denselben SD-Tempfile-/Commit-/Kategorisierungspfad wie WLAN und BLE. Das Linux-Tool sendet 120 Byte pro Chunk, damit der Base64-Rahmen in den 256-Byte-CDC-Empfangspuffer passt; die gemeinsame RPC-Obergrenze bleibt 384 Byte. Bestätigter Offset vor dem nächsten Chunk, kein Überschreiben, getrennte HTTP-/BLE-/USB-Transferzugehörigkeit. Ein Funkwechsel beendet wie bisher einen Funktransfer, aber nicht einen USB-Transfer. Es bleibt insgesamt nur ein Transfer gleichzeitig möglich.
- `python3 tools/firmware/test-usb-upload.py` prüft den Linux-Client gegen ein Pseudoterminal und Fehlerfälle. `firmware/host-tests/usb_upload_test.cpp` prüft Framegrenzen, Legacy-Trennung und die Freigabeliste. Ein Crosscompile und diese Hosttests sind **kein Geräte-Upload-Nachweis**. Der erste echte Upload (`tier-vogel.mp3`, 51.826 Byte) ist im [Geräteprotokoll vom 29.12.2026](testprotokoll-usb-upload-2026-12-29.md) belegt; Hörtest und Dauerabnahme sind davon getrennt.
- [Tiergeräusche und Einzellizenzen](../assets/sounds/README.md).
