# USB-MP3-Upload am Gerät — 29.12.2026

- Vorher: laufender Player im WLAN-Modus, SD/I²S/config=1, Rev275, Volume 6, NFC=1; Tag 1 Arcade / Tag 2 Happy Tune. `nfc-pause` angefordert; Nutzer drehte auf 0 und legte Tag 2 auf, danach `NFC parked` und NFC=3. USB-Leser vor Upload beendet.
- Build `~/.cache/boxbert-usbupload1-20261229/manifest.json`, Kennung `boxbert-v1-commissioning-20261229-usbupload1`, Core 3.3.12/QSPI/NimBLE 2.3.8. Vor Flash sechs Artefakt-Hashes, 25 Quelldateien, Kennung im BIN und zwei Core-Hilfsartefakte geprüft. Anwendungsport scheiterte bei Reenumeration vor dem Schreiben; regulärer Upload am identifizierten Bootloader-Port erfolgreich, geschriebene Bereiche verifiziert, Hard Reset. Kein Full-Erase.
- Erstes `usbInfo` fand wegen einer Framing-Abweichung keine Antwort: ArduinoJson leert den Ziel-`String` vor der Serialisierung; direkter Read-only-Probe bestätigte unpräfixiertes JSON und neue Firmwarekennung. Client und Hosttest darauf abgeglichen; Firmware-Quelltext macht das bereits auf dem Gerät beobachtete Antwortformat jetzt explizit (kein zweiter Flash). `usbInfo`: Protokoll 1, SD und config gesund, Upload inaktiv, Resetgrund 11 des Boots nach dem Upload. Das ist **nicht** der Resetgrund früherer `pups01.mp3`-Neustarts.
- Erste Versuche mit 384 Byte Nutzlast zeigten einen unerwarteten Offset bzw. eine fehlende Chunk-Antwort; kein Neustart im USB-Kernellog und kein finaler Dateieintrag. 384 Byte werden in Base64 zu 512 Zeichen plus Rahmen, der SDK-Standard-RX-Puffer hat 256 Byte. Host auf 120 Byte pro Chunk begrenzt, damit der ganze Request unter 256 Byte bleibt (kein separat gemessener Pufferüberlauf). Drei Hosttests mit dem korrigierten Client grün.
- Erfolgreicher Transfer: `python3 tools/firmware/usb-upload.py assets/sounds/tier-vogel.mp3`, Kategorie `sounds`, Commit-Antwort `/tier-vogel.mp3` mit **51.826 Byte**. Anschließendes getrenntes `diag`: neuer SD-Verzeichniseintrag mit 51.826 Byte, vorherige acht MP3 weiterhin gelistet, SD/I²S/config/NFC=1, Volume 1, BLE-Modus, Rev281 (vor Commit Rev280). Getestet ist die Dateigröße, kein SD-Bytevergleich und kein Akustiktest.
- Tagpfade erneut ausgelesen: **Tag 1 Arcade / Tag 2 Happy Tune**, Introfelder leer. Kein `demo-songs`, keine Änderung an Buttons, Tags, bestehenden Dateien oder Verdrahtung vorgenommen; keine vollständige Button-Konfig-Auslese über USB. Der Vogelclip wurde weder abgespielt noch zugeordnet. Andere Tierdateien nicht hochgeladen.

- Danach meldet der Nutzer „hat geklappt mit dem vogelsound“. Hör-/Funktionstest für den hochgeladenen Vogelclip laut Nutzer erfolgreich; kein eigener USB-Play-Mitschnitt, keine neue Zuordnung beauftragt oder durch Agenten ausgeführt.

Rohbelege: `docs/serial/2026-12-29-usbupload1-{vorher,park,upload-app,upload-bootloader,info,erster-start,upload-fehler,vogel-upload,nachher}.log`.

## Ergänzung: neun weitere Tierclips

Auf Nutzerauftrag neun neue Tier-MP3s nacheinander per USB als `sounds` hochgeladen. Für alle neun Commit bestätigt; den schon vorhandenen Vogel wegen identischer erwarteter Größe übersprungen (nicht überschrieben). Separates SD-Readback: alle zehn `tier-*.mp3` mit jeweils 51.826 B, acht übrige MP3 weiterhin vorhanden, SD/I²S/config/NFC=1, keine Wiedergabe. Revision 287 → 296, Lautstärke 10 vor/nach unverändert, authentifizierte Handy-BLE-Verbindung blieb im Readback bestehen. Beide NFC-Zuordnungen und leere Intros bestätigt; keine Belegungen durch den Upload geändert. Vor weiterem Hörtest vom Nutzer auf 1 reduzieren. Neun neue Clips noch nicht hörgeprüft.

Rohbelege: `docs/serial/2026-12-29-tiersounds-usb-{vorher,upload,nachher}.log`.

## Sessionabschluss 22:20

Nutzer meldet nach der App-Anleitung „hab alles gemacht“, ohne Einzelaufzählung. Nur lesende USB-Abschlussdiagnose (`docs/serial/2026-12-29-sessionabschluss.log`): Rev309, SD/I²S/config/AW/NFC=1, BLE authentifiziert, keine laufende Wiedergabe (Playback 4), Volume **14**, alle zehn Tierdateien vorhanden, Tag 1 Arcade / Tag 2 Happy Tune und leere Intros unverändert. USB-`diag` zeigt keine Buttonpfade; aus Revision und Nutzermeldung keine konkreten Einzelbelegungen ableiten. Kein Agenten-Schreibbefehl nach dem Upload, kein Hintergrundleser. Vor dem nächsten Hörtest leise auf 1 und zuerst die App-Belegungen lesen, nichts pauschal neu zuordnen.
