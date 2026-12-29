# Findings — Foren, Herstellerquellen und eigene Tests (kuratiert)

Praxis-Wissen von Leuten, die es selbst gebaut haben (Foren-Threads, Blogs,
GitHub-Issues) — gesammelt am **01.10.2026**, sortiert nach unseren
Baugruppen. Kein Ersatz für `docs/kernwerte.md` (dort stehen *unsere*
Bauteile), sondern das, was schiefgeht, bevor wir es selbst erleben.

Pflegeregel: Echte Quellen (Forum, Blog, Issue, Herstellerunterlagen) oder
nachvollziehbare eigene Tests mit Protokoll — keine KI-generierten
„Top-10-Artikel". Digitale CAD-/Codeprüfungen ausdrücklich von physischen
Messungen unterscheiden. Jedes Finding mit Quelle und, wenn relevant,
mit „Heißt für Boxbert". Neues oben dran? Nein — beim passenden Thema
einfügen, Datum dazu.

---

## I2S-Audio / MAX98357A

- **TFT „Dateifehler“ ist noch keine Diagnose der SD-Karte (eigener Test,
  11.11.2026).** Nach Nutzerfehlermeldung im Gesamtstand beide gespeicherten
  Pfade vorhanden; USB-Aufruf der echten Buttonhandler9/10 öffnet/decodiert
  `/arcade-music-loop.mp3` und `/fart.mp3`, auch im gemeldeten WLAN-Modus.
  Der physische Kontaktpfad und die ursprüngliche Situation sind damit nicht
  reproduziert. Ein früher kurzer Sound startete nach EOF mehrfach neu; im
  späteren Tracebuild nicht wieder beobachtet. Kein gesicherter Fix/Hoertest.
  Ein früher Funk-Aus-Aufruf startete neu, spätere Funkzyklen einschließlich
  laufendem Decoder erfolgreich — allerdings mit Flush/10-ms-Schrittpausen,
  also verändertem Timing. Nach WLAN→BLE nur ca.18,6 kB Heap im Decoderbetrieb.
  → Exakte Pfade, Caller-/Button-/Encoderereignisse, Decoderfehler und tatsächlichen
  Modus aufzeichnen; keine vorschnelle Neuverdrahtung oder Librarywechsel.
  Speicherreserve und Resetursache bleiben offene Härtungspunkte, ohne einen
  Speicherleck-/Hardwaredefekt zu behaupten. Quelle: eigene Rohlogs
  `docs/serial/2026-11-11-{dateifehler-*,radio-*,player-*}.log`,
  `docs/testprotokoll-gesamtfirmware-2026-11-11.md`.

- **SD-Takt dominiert gemessene MP3-Startstrecke (eigener Vergleich,
  04.10.2026).** Nutzer meldet beim neuen Zwei-Tag-Player ca. 5 s
  Wechselzeit. Danach Zeitstempel: Happy Tune UID→stream-ready **5499 ms**
  bei 1 MHz SD, Queue 1 ms / connecttoFS 30 ms. *Nur* SD auf 4 MHz
  geaendert (NFC-Pause weiterhin 1300 ms): gleicher Pfad **1548 ms**,
  rund 72 % kuerzer. Arcade 1362/1368 ms. Separat NFC-Pause 1300→200 ms:
  Happy Tune 1562/1555 ms, Arcade 1372/1369 ms; keine Startfehler im
  kurzen Mitschnitt. UID liegt nach Erkennung: NFC-Pause vor UID und
  physischer Auflege→Ton-Abstand damit nicht gemessen. stream-ready
  ist kein Nachweis fuer hoerbaren Ton; Nutzer bestaetigt danach auch
  optimierten Hoertest und nimmt Breadboard-Etappe 4 ab. Installierte Audio-Lib
  4.0.0 liest in processLocalFile() vor jedem schrittweisen MP3-/ID3-
  Header-Aufruf bis 65535 Bytes nach. Bei 1 MHz braucht schon ein voller
  solcher Block idealisiert 0,524 s, real mehr; mehrere Startaufrufe
  koennen grosse Datenmengen vor dem ersten Ton lesen. Kein pauschaler
  Zwang, kompletten ca. 655-KB-Puffer vor Audio zu fuellen!
  → SD 4 MHz als aktuell getestet beibehalten; bei weiteren Latenz-
  Optimierungen Messstrecke und jeweils einzelne Stellschraube trennen.
  Mehrere Minuten/20 kontrollierte Wechsel als spaetere Haertung offen.
  Quelle: `docs/testprotokoll-etappe4.md`, eigene Serial-Rohlogs unter
  `docs/serial/etappe4-player-latency-*.log`; eigene Codepruefung
  `etappe4_tag_player.ino`, Audio-4.0.0 `Audio.cpp` (processLocalFile,
  read_ID3_Header), `Audio.h` (MAX_TRANSFER_SIZE).

- **Knackser beim Start/Stop sind normal und behandelbar.** Der MAX98357A
  zentriert seinen Analog-Ausgang bei VCC/2; fährt der I2S-Stream mit
  Nullen hoch/runter, hörst du einen Pop. Abhilfe: Samples am Anfang und
  Ende des Streams softwareseitig ein-/ausblenden (Fade-in/Fade-out).
  → Heißt für Boxbert: In die Firmware — Play/Pause mit kurzem Fade bauen,
  nicht hart abschalten.
  Quelle: [EE StackExchange „MAX98357A popping noise"](https://electronics.stackexchange.com/questions/723166/max98357a-creating-popping-noise-understanding-i2s-for-stm32), [esp32.com I2S-Crackling-Thread](https://www.esp32.com/viewtopic.php?t=4872)
- **Sample-/Slot-Format nicht aus dem Höreindruck erraten.** Die frühere
  pauschale Aussage „Chip will nur 16 Bit, 32 Bit knistert“ war hier
  nicht belegt und ist keine Fehlersuchregel. Bei Störungen tatsächliche
  Decoder-/I2S-Einstellungen gegen Datenblatt und Beispiel der verwendeten
  Library prüfen, nicht ungeprüft `I2S_DATAFORMAT_16B` erzwingen. Für die
  getestete ESP_I2S-Referenz siehe `docs/testprotokoll-etappe1.md` und
  `firmware/tests/etappe1_audio_led/`; MP3-Player nutzt andere Audio-API.
- **Stottern bei WLAN/Webserver-Betrieb** kommt meist aus DMA-Underruns
  bzw. CPU-Core-Wechseln. Bewährte Werte aus der Community:
  DMA-Buffer erhöhen (~`buffer_count = 16`, `buffer_size = 1024`) und Audio
  auf einen Core binden, WLAN-Kram auf den anderen. PSRAM wird für
  WLAN-Audiostreams praktisch zwingend gebraucht — haben wir (2 MB).
  → Heißt für Boxbert: Etappe 5 (Webserver + Audio gleichzeitig) ist der
  kritische Moment; wenn es stottert, erst DMA-Buffer, dann Core-Pinning.
  Quelle: [ESP32-audioI2S-Issue #142](https://github.com/schreibfaul1/ESP32-audioI2S/issues/142), [audio-tools-Diskussion #1930](https://github.com/pschatzmann/arduino-audio-tools/discussions/1930)
- **ESP_I2S (Arduino-Core 3.x): Ohne `setPins()` läuft alles — nur kein Ton.**
  `i2s.begin()` und `write()` funktionieren ohne Pin-Zuweisung fehlerfrei
  (Rückgabewert ok, Bytes gezählt), aber die GPIO-Matrix verbindet die Pins
  nie mit dem I2S-Controller → tote Stille bei grüner LED. Vor `begin()`
  IMMER `i2s.setPins(bclk, ws, dout)` aufrufen (Reihenfolge:
  BCLK, LRC, DOUT — Amp-DIN ist aus ESP32-Sicht DOUT!). Eigenes Symptom
  am 02.10.2026 erlebt, Debugging in `docs/testprotokoll-etappe1.md`.
  Quelle: Beispiel `ESP_I2S/examples/Simple_tone` im arduino-esp32-Core
- **MAX98357A: Pinreihenfolge am Silkscreen prüfen, nicht raten.**
  **Korrektur 09.10.2026:** Nutzerfotos und Bestätigung passen zum
  bestellten Adafruit ADA3006 einschließlich Pinlabels und Schraubklemme.
  Die frühere „schwarzer Klon / völlig anderes Adafruit-Layout“-Einordnung
  war nicht belastbar. `VIN, GND, SD, GAIN, DIN, BCLK, LRC` ist die Reihe
  von der VIN-Seite gelesen, kein Klon-Beweis. Durchgangstest bestätigt
  nur die Verdrahtung, nicht die richtige Signalzuordnung.
  Quellenvergleich: `docs/cad/2026-10-09-max98357-mount/`,
  `docs/testprotokoll-max98357-mount.md`. Bestätigte Verdrahtung unverändert.
- **MAX98357A: SD-Pin ist ein Analog-Schwellwert-Pin, kein Digital-Ein/Aus.**
  Datenblatt-Modi: < 0,16 V = Shutdown · 0,16–0,77 V = nur rechter Kanal ·
  0,77–1,4 V = nur linker Kanal · > 1,4 V = Mono-Mix (L+R)/2. Ein „halbhoch
  hängender" Pin (z. B. halber Kontakt) kann also rechte-Kanal-Modus
  erzeugen: Das Mono-Links-Slot-Signal wird dann nicht ausgegeben →
  unsichtbar stumm. Fix: SD fest an 3,3 V.
- **Subjektiver Hörtest ist keine Schalldruckmessung (Klarstellung
  04.10.2026).** AMP 10/32767 wurde noch gehört; der relative digitale
  Pegel ist kein dB(A)-Wert. Frühere MAX_AMP-/65/85-dB-Angaben hatten
  keinen dokumentierten akustischen Mess-/Normnachweis für Boxbert.
  Keine kindersichere Grenze daraus berechnen; aktuelle leise Volume-6-
  Referenz und nötige spätere Bewertung in `docs/audio-safety.md`.
  Quelle: tatsächlich dokumentierter Hörtest `docs/testprotokoll-etappe1.md`
  und Nutzer-Hörtests der Etappen 2–4; keine neue Normprüfung behauptet.

## SD-Karte

**Eigener Endaufbautest14.11.2026 — fehlgeschlagener Mount ist nicht gleich
fehlende/gelöschte Karte:** Laufender Gesamtstand meldete SD0/config0 und leere
RAM-Pfade. Nutzer bestätigt Karte steckt, Verkabelung unverändert. Nach gezieltem
NutzerRESET wiederSD/config1 und gespeicherte Zuordnungen/achtMP3 gelistet;
späterer Vorführflash startet ebenfallsmitSD/config1. Ursache nicht lokalisiert,
keine Kontakt-/Power-/Timinghypothese als belegt behandeln. **Heißt für Boxbert:**
BeiSD0 zuerst aktuellenBoot/Mount und gespeicherteDaten unterscheiden, keine
Defaultkonfiguration darüber speichern und nicht reflexartig umverdrahten.
Keine Kartenintegritäts-/Dauerprüfung daraus ableiten. Belege:
`docs/testprotokoll-vorfuehrung-2026-11-14.md`,
`docs/serial/2026-11-14-demo-after-user-reset.log`,
`docs/serial/2026-11-14-demo1-after-flash.log`.

- **FAT32, max. 32 GB, sonst geht gar nichts.** exFAT unterstützt die
  Standard-Library nicht — Karte wird einfach nicht erkannt.
  → Heißt für Boxbert: Unsere Verbatim 32 GB ist exakt richtig; am PC
  wirklich FAT32 formatieren (Windows bietet bei 32 GB exFAT als Default an).
  Quelle: [Arduino-Forum exFAT-Thread](https://forum.arduino.cc/t/exfat-microsd-card-cant-initiate-on-esp32/1380343)
- **`send_op_cond`-/Init-Fehler** kommen typischerweise von fehlenden
  Pull-ups auf den Datenleitungen oder von billigen Level-Shift-Modulen.
  → Heißt für Boxbert: Unser MSD-AADP-Modul hat einen Onboard-Regler
  (kernwerte.md); wenn die Karte trotzdem nicht initialisiert, Drahtbrücken
  und Kabellängen prüfen, bevor man am Modul zweifelt.

## SPI-Bus-Sharing (SD + PN532)

- **Eigene Beobachtung (03.10.2026): Erst mit getrenntem SD-MISO antwortet
  der PN532.** Unveränderter Sketch, SD-CS bereits HIGH, SPI 100 kHz;
  vor Trennen keine Firmware-Antwort, danach „Chip erkannt,
  Tag-Konfiguration fehlgeschlagen“. Starker Hinweis auf Störung durch
  den SD-MISO-Zweig; nicht durch Buspegelmessung oder Rückvergleich
  bestätigt. Nach lokaler Konfigurationskorrektur UID E3:2F:F6:33
  wiederholt erkannt. Rückvergleich 21:40 mit SD-MISO wieder verbunden:
  SD-zuerst-Init und getrennte SPI-Transaktionen helfen nicht, NFC meldet
  Invalid ACK; SD und Audio-Stream starten. Damals separater SPI-Bus
  vorgeschlagen; inzwischen durch bestaetigten I2C-Aufbau ueberholt.
  Historischer Befund, kein neuer Integrationsnachweis aus diesem alten
  Sketch. Nicht vorschnell NFC-Modul fuer defekt erklaeren.
  Quelle: eigene Hardware-Tests, `docs/testprotokoll-etappe4.md`.
- **Gemeinsamer Bus zwischen SD-Reader und RFID führt häufig zu Bus-Lockups**
  — es ist DIE bekannte Schwachstelle solcher Projekte. Forumslage: Uneins,
  ob Pull-ups/CS-Widerstände das zuverlässig fixen; als zuverlässiger gilt
  ein zweiter SPI-Bus.
  → Historischer Plan fuer Boxbert, inzwischen ueberholt: **PN532 I2C**,
  SD SPI, kein gemeinsamer SD-/NFC-MISO mehr. Zweiten NFC-SPI-Bus nicht
  erneut als aktuellen Plan empfehlen. Bei anderen SPI-Erweiterungen
  korrekte CS-/Busfreigabe weiterhin beachten.
  Quelle: [StackExchange RFID+SD-Thread](https://stackoverflow.com/questions/75639315/using-rfid-and-sd-card-reader-at-the-same-time-with-spi-and-esp32-not-working)

## PN532 (NFC)

- **Tagwarten ohne gemeinsamen Wire-Mutex (eigener Code-/Gerätetest13.11.2026).**
  Adafruit1.3.4-`sendCommandCheckAck` wartet nach ACK zusätzlich auf Zielantwort;
  „startPassive“-Name alleine garantiert keine kurze Mutexbelegung. Neuer
  Gesamtstand trennt TX/ACK/RDY/UID in kurze Transfers, sendet bei ausstehendem
  Target keinen neuen Suchbefehl und geht bei Fehler ohne Auto-Retry inFault.
  Tag1→Arcade-Decoder→natürlichesEOF und Encoderrequested=actual2..6 geloggt,
 19native Sanitizertests inkl.State-Mock grün. Nutzer bestätigt danach Ton/TFT
  für diesen Tag1-Start. Echte AW-Bedienung während langer Tagpause bleibt offen. Parkanforderung erst bei leerer Pending-
  Strecke ausführen; erste kurze Probe blieb pending und wurde zurückgenommen.
  Später vor Volume12-Flash nach Nutzerkartenaktion Park3 bestätigt, danach
  Scanner/Decoder wieder gestartet; kein allgemeiner Power-Cycle-/Dauernachweis. Quelle: eigener Runtimecode und
  `docs/testprotokoll-nfc-integration-2026-11-13.md`, dort verlinkte Rohlogs.

- **IRQ erst nach der I2C-pollenden API ablesen ist kein Leitungsnachweis
  (eigener Endaufbauvergleich11.11.2026).** Karte lag laut Nutzer durchgehend
  auf. `startPassiveTargetIDDetection()` liefert ready=1, danach GPIO12HIGH.
  Erste Probe wartete deshalb fälschlich weiter auf LOW. Ausstehende Antwort
  ohne neuen PN532-Befehl checksum-geprüft gelesen: UID E3:2F:F6:33. Korrigierte
  Probe akzeptiert fertige Antwort und beobachtet GPIO12-CHANGE bereits während
  Suche/Auslesen:2LOW-/2HIGH-Flanken, UID erfolgreich, danach HIGH. Leitung also
  aktiv, kein Defekt/Umverdrahtungsbedarf aus dem früheren HIGH-Snapshot ableiten.
  Ursache des genauen Deassert-Zeitpunkts nicht unabhängig gemessen; API liest
  bereits RDY/ACK. Kein Nachweis für spätere Neuauflage, jede einzelne IRQ-Ursache
  oder Wake. → Im gemeinsamen I2C-Bus kurze Transfers sperren, nicht Tagwarten
  unter dem Wire-Mutex; die „startPassive“-API wartet in1.3.4 trotzdem via
  sendCommandCheckAck auf Zielantwort. Quellen: installierte Adafruit1.3.4-
  Implementierung/IRQ-Beispiel, eigene Logs `2026-11-11-nfc-uid-once.log`,
  `nfc-pending-response.log`, `nfc-uid-irq-edges.log` unter`docs/serial/`
  (jeweils Datumspräfix11.11.), Gesamtprotokoll und Übergabe.

- **Host-Timeout 0 besteht grundlegenden I2C-Wechsel-/Starttest
  (04.10.2026, ca. 20:34–20:42).** Separater `etappe4_nfc_switch`,
  Referenz-Init und Erfolgs-Pause beibehalten, Host-Timeout 500→0:
  TAG1→TAG2→TAG1→TAG2 im selben Lauf, SWITCHES 3; Rueck-/Hinwechsel
  nach jeweils angeforderter tagloser Pause erfolgreich. Nach angefordertem
  Kaltstart ohne Tag spaeter Tag 1 erkannt (READS 14→22, SWITCHES 0).
  Pausendauern nicht unabhaengig gemessen, kein Dauertest/Audio-Nachweis.
  Codepruefung: Adafruit PN532 1.3.4 gibt bei Host-Timeout false zurueck,
  ohne in diesem Pfad explizit eine PN532-Suche abzubrechen; erneuter
  Aufruf schreibt neuen Suchbefehl. Ueberlappung als plausible Hypothese,
  genaue Ursache nicht bewiesen. Timeout 0 ist der dokumentierte Default
  und darf ohne Tag unbegrenzt warten.
  → Fuer Audio niemals diesen Aufruf direkt in audio.loop-Hauptloop:
  neuer Player nutzt eigene NFC-Task/Queue; inzwischen mit SD/I2S und
  optimiertem Hoertest vom Nutzer als Breadboard-Meilenstein abgenommen.
  Langzeit-/WLAN-Last bleibt spaetere Haertung.
  Quelle: eigene Serial-Tests `docs/testprotokoll-etappe4.md`, installierte
  `Adafruit_PN532.cpp` (`readPassiveTargetID`, `sendCommandCheckAck`,
  `waitready`) und `examples/readMifare` (Adafruit PN532 1.3.4).

- **Beide vorhandenen Tags ueber I2C lesbar, Tagwechsel noch nicht stabil
  nachgewiesen (04.10.2026, ca. 20:20–20:24).** Im unveraenderten
  `etappe4_nfc_i2c` jeweils nach USB-Kaltstart mit allein aufgelegtem Tag:
  Tag 1 `E3:2F:F6:33`, Tag 2 `01:8C:F1:6E`, beide 4 Bytes, jeweils neun
  identische Ausgaben in 12 Sekunden. Beim Wechsel von Tag 1 zu Tag 2
  ohne Neustart zuvor keine UID, nur wiederholter Bereitschaftstext.
  Dieser Text stammt aus setup() und belegt keine aktuelle Busantwort.
  → Beide Tags sind lesbar; spaeteren erfolgreichen Wechseltest siehe
  Finding oben. Die Einzelreferenz unveraendert erhalten. Ursache
  des Wechsel-Fehlschlags offen, weder Tagdefekt noch bestimmter Bus-/
  Treiberfehler bewiesen. UIDs identifizieren noch keinen genauen Chiptyp.
  Quelle: eigene Serial-Beobachtung, `docs/testprotokoll-etappe4.md`;
  UID-/Dateipfad-Uebersicht: `hardware/nfc-tags.md`.

- **Neu reproduzierter I2C-Leseerfolg und eigene Diagnose-Regression
  (04.10.2026, ca. 20:20).** Unveraenderter `etappe4_nfc_i2c` mit
  Adafruit PN532 1.3.4, I2C 100 kHz, SAMConfig und 500-ms-Host-Timeout:
  nach USB-Power-Cycle mit aufgelegtem Tag 1 neun gleiche Lesungen
  `E3:2F:F6:33` (4 Bytes) in 12 Sekunden. Der neu geschriebene
  `etappe4_inventory` hatte dagegen bei zwei Versuchen keine UID
  geliefert; nach dem ersten Versuch keine I2C-Adressen mehr sichtbar,
  durch Power-Cycle fuer die Chipabfrage behebbar. Inventory unterscheidet
  sich durch zusaetzliche Retry-Konfiguration, kuerzeren Host-Timeout
  und weitere Details; keine einzelne Ursache nachgewiesen.
  → Fuer Boxbert: funktionierenden Einzeltest als Referenz erhalten,
  Inventory nur als SD-Dateilisten-Nachweis verwenden. Keine Hardware-
  oder Clock-Stretching-Ursache aus diesem Vergleich behaupten. Der
  Sketch-Hinweis `NTAG215 auflegen` identifiziert keinen Tagtyp.
  Quelle: neue eigene Serial-Beobachtung, `docs/testprotokoll-etappe4.md`.

- **Installierte Seeed-PN532-Lib verwirft leere Konfigurationsantworten
  (03.10.2026).** `SAMConfig()` und `setPassiveActivationRetries()`
  prüfen `0 < readResponse(...)`; SAMConfiguration und RFConfiguration
  liefern gültige Antworten mit null Nutzdaten. Der Transport gibt
  dafür 0 zurück (>=0 ist laut `PN532Interface.h` Erfolg).
  Lokaler Workaround im Direkttest sendet die beiden Kommandos selbst
  und verlangt ACK plus gültigen Antwortframe mit Länge=0. Danach
  bestätigt: „PN532 bereit“, laufendes Polling mit gültigen Antworten
  (noch null Targets). Quelle: installierte `PN532/src/PN532.cpp`,
  `PN532_SPI.cpp`, `PN532Interface.h`, eigene Hardware-Beobachtung in
  `docs/testprotokoll-etappe4.md`. Globale Bibliothek nicht geändert.
- **Eigener Direkttest: `nfc.begin()` fehlte (03.10.2026).** In der
  installierten Seeed-PN532-Lib setzt erst `begin()` SS als Ausgang und
  ruft Wakeup auf. `SPI.begin()` allein ersetzt das nicht. Korrigierter
  isolierter Test (SD-CS HIGH, 100 kHz, LSBFIRST, MODE0) blieb trotzdem
  ohne Chipantwort; der Fehler erklärt daher nicht nachweislich das
  gesamte Problem. Quelle: lokales Beispiel
  `PN532/examples/iso14443a_uid`, `PN532/src/PN532.cpp`,
  `PN532/src/PN532_SPI.cpp`; eigene Beobachtung:
  `docs/testprotokoll-etappe4.md`.
- **HSU-Pinlabels der Elechouse/HW-147-Platine in unserer Doku zunächst
  vertauscht (04.10.2026).** Web-Gegenprüfung: HSU verwendet bei der
  gemeinsamen I2C/UART-Stiftleiste SDA/TXD als PN532-Ausgang und SCL/RXD als
  PN532-Eingang. Daher: SDA/TXD → Host-RX, SCL/RXD → Host-TX. Tasmota nennt
  explizit `D1 -> SCL/RXD`, `D2 -> SDA/TXD`; eine zweite Verdrahtungsquelle
  nennt `SDA/TxD`, `SCL/RxD`. Unsere frühere Tabelle war umgekehrt. Der
  isolierte HSU-Test meldete `Ack: Timeout`, was bei TX→TX/RX→RX passt;
  nach Korrektur noch nicht neu getestet. Clone-Rückseiten-Silkscreen prüfen.
  Quellen: [Elechouse V3 Manual](https://www.elechouse.com/elechouse/images/product/PN532_module_V3/PN532_%20Manual_V3.pdf),
  [Tasmota-Issue #5497](https://github.com/arendst/Tasmota/issues/5497),
  [Raspberry-Pi-StackExchange](https://raspberrypi.stackexchange.com/questions/82220/connecting-elechouse-pn532-v3-to-raspberry-pi-5v-or-3-3v),
  eigene HSU-Messung in `docs/testprotokoll-etappe4.md`.
- **Serial1-Loopback am Feather bestanden (04.10.2026).** Mit PN532-Daten-
  leitungen getrennt und IO39/TX direkt auf IO38/RX zurückgeführt, empfängt
  die installierte HSU-Diagnose den eigenen Frame (`00 00 FF 02 FE D4`) statt
  eines Timeouts. Damit sind Feather-UART, Pinroute und Sketch-Baudrate
  funktionsfähig; der echte PN532-HSU-Test liefert nach Power-Cycle weiterhin
  keinen ACK. Quelle: eigene Hardwaremessung,
  `docs/testprotokoll-etappe4.md`.
- **PN532-HSU-Pegel nicht direkt Feather-kompatibel (04.10.2026).**
  Elechouse V3 nennt den eingebauten Level-Shifter „Standard 5V TTL for I2C
  and UART, 3.3V TTL SPI“; V4 nennt dieselben Pegel und V3/V4-Kompatibilität.
  Nutzer maß bei VCC=3,27 V **4,1 V am TXD/SDA, isoliert vom Feather**.
  Das bestätigt >3,3 V am Modul-Ausgang: nicht direkt an den nicht
  5V-toleranten Feather-RX/IO38 anschließen. Das kann den GPIO beschädigen
  und kann den HSU-Ausfall erklären. Noch kein Pegelwandler-Test; bis dahin
  HSU stoppen. Inzwischen laeuft unser konkreter Aufbau per I2C mit
  geprueftem Ruhepegel; kein neuer SPI-/HSU-Versuch noetig. Quellen: [Elechouse V3 Manual](https://www.elechouse.com/elechouse/images/product/PN532_module_V3/PN532_%20Manual_V3.pdf),
  [Elechouse V4 Specs](https://www.elechouse.com/product/pn532-nfc-rfid-module-v4/),
  eigene Messung in `docs/testprotokoll-etappe4.md`.
- **SWHSU-YouTube-Beispiel nicht direkt auf Feather übertragbar.** `PN532_SWHSU`
  benutzt SoftwareSerial, im Beispiel RX=GPIO3/TX=GPIO2. Bei Boxbert ist IO3
  SDA und IO2 für eine Board-Taste reserviert; außerdem fehlt `SoftwareSerial.h`
  in der installierten Umgebung und SWHSU ist in PN532-Arduino 1.1.0 opt-in.
  Der getestete `PN532_HSU` mit Serial1/IO38/39 ist der passendere Weg.
  Quelle: installierter PN532-Arduino-1.1.0-README/Quellcode, eigene
  Kompilierprobe.
- **Clone-Module sind stark unterschiedlich** (z. B. HW-147C): DIP-Schalter-
  Beschriftung, Pegelwandlung und Library-Kompatibilität variieren.
  Bibliotheken defaulten auf ~1 MHz SPI; manche Setups laufen erst bei
  deutlich weniger.
  → Heißt für Boxbert: Vor dem ersten Anschließen DIP-Stellung physisch
  gegenmodulieren (steht schon so in `breadboard-testing.md`), SPI-Clock
  konservativ starten, falls SPI ueberhaupt verwendet wird. I2C-
  Forenprobleme sind keine Diagnose fuer unser Modul: Entscheidung
  inzwischen durch bestaetigten I2C-Aufbau ueberholt (04.10.2026).
  Quelle: [Arduino-Forum PN532-Thread](https://forum.arduino.cc/t/esp32c6-pn532-nfc-reader-hw-147c-spi-i2c-communication-not-working-didnt-find-pn53x-board/1415164), [esp32.com ESP-IDF/PN532](https://esp32.com/viewtopic.php?p=142068&t=43567)
- **Unser HW-147-Klon läuft über I2C direkt am Feather — Tag-Lesen bestätigt
  (04.10.2026, Abend).** DIP auf I2C (1 ON / 2 OFF), Ruhelage des Busses
  gemessen 3,3 V an SDA/SCL (anders als die 4,1 V am SDA/TXD-Pad im
  HSU-Kontext), direkter Anschluss SDA→IO3, SCL→IO4 ohne Pegelwandler.
  I2C-Scan: PN532 auf 0x24 (plus onboard MAX17048 auf 0x36), FW v1.6;
  Nutzer meldet funktionierenden Tag-Lesetest. Konsequenzen:
  - HSU endgültig verworfen (Pegelwandlung nötig, kein Vorteil) und
    Plan B (eigener SPI-Bus) nicht mehr nötig; SD hat den SPI-Bus allein,
    das MISO-Bussharing-Problem ist obsolet. IO9/IO38 frei.
  - Inzwischen UID-/Wechseltests neu reproduziert und neuer NFC+SD+Audio-
    Player mit optimiertem Hoertest vom Nutzer abgenommen. Timeout 0 in
    eigener Task, Queue zum Audio-Hauptloop, NFC-Pause 200 ms. Weitere
    Wire-Clients spaeter synchronisieren. Fruehere 500-ms-Suchfehler
    bleiben nicht abschliessend diagnostiziert; keine pauschale Clock-
    Stretching-/Hardwaredefekt-Erklaerung. Minutenlast/20 kontrollierte
    Wechsel als spaetere Haertung offen, nicht als bestanden behaupten.
  Quelle: eigene Messung und Beobachtung, `docs/testprotokoll-etappe4.md`
  (04.10.2026, Abend).

## WS2812 / NeoPixel

- **3,3-V-Logik an 5-V-versorgten WS2812 liegt unter dem Dateneingang-**
  Schwellwert (~3,5 V) → Flackern. Bewährte Fixes in der Community:
  echter Level-Shifter (74AHCT125), oder Versorgung des Sticks per
  Dioden-Drop auf ~4,3 V senken, oder ein „Opfer-Pixel" als Puffer.
  → Für Boxbert keine pauschale 1N4148-Lastdiode für den ganzen 8-LED-
  Stick freigeben. Pegelwandler oder passend belastbare Alternative
  nach Strom-/Spannungsprüfung planen; Forumslösung ist keine Abnahme
  für unseren Stick. Prüfgrenzen in `docs/power-plan.md`.
  Quelle: [AllAboutCircuits-Level-Shifter-Thread](https://forum.allaboutcircuits.com/threads/fast-and-accurate-3-3v-to-5v-level-shifter-for-neopixel-addressable-led-ws2812b-wled-esp32-project-needed.207614/), [r/WLED](https://www.reddit.com/r/WLED/comments/1hdlz6e/esp32_logic_level_shifter_ws2812b_keeps_flickering/)
- **FastLED-Flackern auf ESP32:** Umstellen von `FASTLED_SHOW_CORE` 0 → 1
  (WLAN-Kram läuft auf Core 0 und stört das Bit-Banging).
  → Heißt für Boxbert: Falls wir FastLED statt NeoPixel-Lib nutzen und es
  flackert, sobald WLAN an ist — erst diese Konstante drehen.

## TFT (ST7789, onboard Reverse-TFT-Feather)

- **`tft.init(240, 135)` ist falsch für das 1,14"-240×135-Panel (eigener
  Befund, 07.10.2026).** Die Lib rechnet die GRAM-Offsets nur bei
  `init(135, 240)` (Portrait-Maße) richtig — das steht im Lib-Beispiel
  `graphicstest_st7789` („//tft.init(135, 240); // Init ST7789 240x135“).
  Mit (240, 135) fällt der Aufruf durch keinen Offsets-Sonderfall:
  Inhalt landet in der Display-Mitte, Ränder zeigen geflecktes
  uninitialisiertes GRAM; Zeilen oben fehlen sichtbar. Korrektur im
  `etappe7_gesamtmonitor` mit `init(135, 240)` + Rotation 1 bestätigt
  (Nutzer: „sieht alles super aus, funktioniere alles“).
  **Achtung:** Die Etappe-0-Referenz `etappe0_tft` nutzt denselben
  falschen `init(240, 135)` — sie „lief“ bei der Abnahme, weil der
  kleine Text links oben zufällig lesbar war; Abnahmebefund „TFT ok“
  gilt nur eingeschränkt. Sketch bleibt als Referenz unangetastet;
  jeder neue TFT-Code benutzt `init(135, 240)`.
  Quelle: installierte Adafruit-ST7735/ST7789-Lib 1.11.0,
  `Adafruit_ST7789.cpp` Offset-Sonderfälle + Beispiele.

## AW9523 (GPIO-Expander)

- **29.12.2026, eigener Tasten-Nachtest:** Die Player-Statuszeile `AW=1`
  erschien auch im gezielten Versuch ohne `BUTTON`-Ereignis für 44 mm Rot
  (laut Zuordnung P13), während andere AW-Tasten zuvor erkannt wurden.
  `AW=1` ist kein Nachweis einzelner Eingänge; Rohflanken separat prüfen.
  [Test und Rohlog](testprotokoll-tasten-nachtest-2026-12-29.md).
- **29.12.2026, eigener Player-Nachtest:** Die fünf Arcade-Tasten ohne
  bisherigen Player-Nachweis liegen alle an Bank P1, die erkannten an P0
  bzw. direkt am Feather. Gelb 30 mm und Weiß 30 mm erneut in der Rohdiagnose
  belegt, im zurückgeflashten Player ohne Ereignis. Der Diagnosesketch und
  [Adafruits `inputGPIO()`](https://github.com/adafruit/Adafruit_AW9523/blob/master/Adafruit_AW9523.cpp)
  wählen 0x00 und 0x01 jeweils explizit; der bisherige Player las zwei Bytes
  ab 0x00. [AW9523B-Datenblatt V2.4](https://doc.awinic.com/doc/202403/deffbf3b-7e7b-4ff6-8e91-fd85e2d845d5.pdf),
  S. 16, beschreibt auch Mehrbyte-Reads; daraus folgt kein generelles
  Burst-Verbot. Nach isoliertem Wechsel auf Einzelreads kam für Gelb 30 mm
  `BUTTON id=1` an; beim anschließenden Medienstart zeigte das Board eine
  Neuinitialisierung, im Leerlauf reproduziert (USB-Neuanmeldung und
  Display-Neustart laut Nutzer). Resetgrund offen, keine Wiedergabe-
  oder Gesamtfreigabe; keine Messung der alten Burst-Daten.
  [Rückflash und Nachtest](testprotokoll-player-rueckflash-2026-12-29.md).

- **GPIO-Modus und LED-Stromsenke unterscheiden (Herstellerprüfung,
  04.10.2026).** Adafruit zeigt GPIO-LED mit Widerstand; erst
  `AW9523_LED_MODE` bietet Konstantstrom-Senke (Kathode an Port),
  `analogWrite` setzt den Dimmwert. VIN am Feather laut Hersteller
  **3V3**, keine +5 V auf diese Rail. AB30L5-Widerstände bleiben erhalten.
  5-V-Portspannung, Reset-/Gesamtstromgrenzen und Stromsenken-Reserve
  noch anhand Datenblatt/Schaltplan prüfen; kein bereits bestandener
  Button-LED-Test und keine ungeprüfte Maximalstrom-/API-Angabe.
  Quelle: [Adafruit Arduino-Beispiele](https://learn.adafruit.com/adafruit-aw9523-gpio-expander-and-led-driver/arduino),
  [Pinouts](https://learn.adafruit.com/adafruit-aw9523-gpio-expander-and-led-driver/pinouts);
  aktueller Prüfplan `docs/power-plan.md`.
- **Register-Map aus dem Gedaechtnis = gefaehrlich (eigene Messung,
  07.10.2026).** Erste Etappe-6-Version las den Eingangszustand aus Reg
  0x06 (ist laut Bibliothek **INTENABLE0**) und schrieb "LEDMODE" ins
  Reg 0x11 (ist **GCR**) mit 0xFF -> globaler Konstantstrom-LED-Modus,
  A0 dauerhaft LOW. Symptom: I2C fehlerfrei, CONFIG-Readback plausibel,
  Pin trotzdem immer 0 — ACK beweist nicht, dass der Wert das Register
  erreicht, das man im Kopf hat. Korrektes Map laut Adafruit_AW9523.h:
  INPUT0=0x00, OUTPUT0=0x02, CONFIG0=0x04 (Bit 1=Eingang), CHIPID=0x10
  (liest 0x23), GCR=0x11, LEDMODE0=0x12/0x13, SOFTRESET=0x7F (0
  schreiben = Reset). LEDMODE-**und** CONFIG-Bits sind invertiert
  (Bibliothek schreibt ~pins; Registerbit 0 = LED-Sink, 1 = GPIO).
  Chip-ID-Check + Soft-Reset wie lib begin() sind billige Absicherung.
  Quelle: [Adafruit_AW9523.h/.cpp](https://github.com/adafruit/Adafruit_AW9523),
  Rohlogs `docs/serial/etappe6-aw9523-*`; Protokoll Etappe 6, Teil 2.
- **LED-Last klemmt den Eingangspin (eigene Beobachtung, 07.10.2026).**
  LED (Anode A0, Kathode GND) am Taster-Eingangspin: LED leuchtete
  unbetaetigt (ueber den 10k-Pull-up), Chip las trotzdem dauerhaft LOW
  — Pegelklemmung durch LED-Vorwaertsspannung unterhalb der HIGH-
  Schwelle. Regel: Eingangspins nur Pull-up + Taster sehen lassen;
  LED auf eigenen Port mit definierter Ansteuerung.
  Rohlog: `docs/serial/etappe6-aw9523-diag-a0.log`.
- **Breakout hat 17 VIN-Pads (Nutzer-Silkscreen-Check, 07.10.2026).**
  16 Port-VIN-Pads neben den GPIOs + 1 Haupt-VIN, intern dieselbe Rail
  (Adafruit-Guide: "connect the LED anode to one of the many VIN pads").
  Zweck: kurze LED-Anoden-Anschluesse ohne lange Draehte. Bei Boxbert:
  VIN=3,3 V — 5-V-LED-Einheiten (AB30L5) darueber nur schwach/dunkel,
  getrennte 5-V-LED-Rail bleibt Pruefthema in `docs/power-plan.md`.
  Quelle: [Adafruit AW9523-Guide](https://learn.adafruit.com/adafruit-aw9523-gpio-expander-and-led-driver/overview)
  ("one of the many VIN pads").
- **A0/A1-Adress-Pads live umzulöten kann den Chip einfrieren** (Community-
  Berichte) und **3,3-V-Outputs schalten manche 5-V-Verbraucher nicht
  sicher**.
  → Heißt für Boxbert: Adresse einmal setzen (0x58 passt, nichts anderes am
  Bus), dann nie wieder anfassen. Die 12-V-44-mm-LEDs hängen ohnehin nicht
  am AW9523 (siehe entscheidungen.md).
  Quelle: [Adafruit-Forum AW9523](https://forums.adafruit.com/viewtopic.php?p=1014497)

## Strom / Deep Sleep

- **Chip-Datenblatt ≠ Board-Realität.** Der nackte ESP32-S3 zieht im Deep
  Sleep ~7–8 µA; komplette Dev-Boards gemessen zwischen **25 µA und
  692 µA**, je nach Lade-IC, Regler, Pegelwandlern und Peripherie. Adafruit
  gibt für unser Feather ~40–50 µA an — das ist ein *Board-Sollwert*, kein
  Gesamtsystem.
  → Sleep-Strom mit geeignetem uA-Messaufbau messen, kein gewöhnlicher
  USB-Meter als uA-Nachweis. PN532 hängt aktuell am 3V3-Header, nicht
  hinter Boost-EN oder der TFT/STEMMA-Rail. Separate abschaltbare
  3,3-V-Versorgung erst planen; den externen Stick seiner realen Rail
  zuordnen, Rückspeisung prüfen (`docs/power-plan.md`). Herstellerprüfung
  04.10.2026: [Feather Power Management](https://learn.adafruit.com/esp32-s3-reverse-tft-feather/power-management).
  Quelle: [lucidar.me ESP32-S3-Deep-Sleep-Messungen](https://lucidar.me/en/esp32/power-consumption-of-esp32-s3-devkitm-1/), [Espressif Current-Consumption-Doku](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-guides/current-consumption-measurement-modules.html)
- **WLAN-TX-Spikes bis ~310 mA.** Beim Abspecken des Akkus/Boosts
  einkalkulieren, nicht nur den Audiogrundlast-Fall.
  → Heißt für Boxbert: Beim Boost-Hörtest prüfen, ob Audioverzerrungen und
  WLAN-TX gleichzeitig auftreten können (Brownout-Symptom: spontaner
  Reboot). Ggf. Kondensator an VIN des Verstärkers.

## arduino-esp32-Core 3.x (Migration)

- **3.x ist kein Drop-in von 2.x:** Standard-UART-Pins wurden auf mehreren
  SoCs geändert (z. B. ESP32 UART1 auf GPIO26/27), und direkte Upgrades von
  1.x/2.x brechen SPIFFS (`SPIFFS.begin()` schlägt fehl).
  → Heißt für Boxbert: Wir starten frisch auf 3.x und halten Pins nur in
  `firmware/Config.h` — dann betrifft uns UART-Default-Änderung nicht, und
  SPIFFS-Never-Used-Szenarien vermeiden wir, indem wir für Konfigdaten
  (falls überhaupt nötig) von Anfang an LittleFS nutzen, nicht SPIFFS.
  Quelle: [Offizielle Migrations-Guide 2.x→3.0](https://docs.espressif.com/projects/arduino-esp32/en/latest/migration_guides/2.x_to_3.0.html), [Random Nerd Tutorials dazu](https://randomnerdtutorials.com/esp32-migrating-version-2-to-3-arduino/)

## BLE / NimBLE — Gerätebefund 11.11.2026

- **13.11.2026, BLE-Soforttimeout durch neueren Aktivitätsstempel:** Auf echtem
  Android/Chrome meldet sich GATT an, hello wird gelesen,105ByteAntwort erzeugt,
  aber Gerät trennt per eigenem drop-timeout1ms später. Zweimal im Trace:
 104090→104091ms und128435→128436ms. Loop-Eintritt`now` war älter als in
  `bleResponse` frisch gesetztes`bleAt=millis()`; unsignedSubtraktion lief über.
  Gleiche Zeitdomänen-Falle wie vorhandener Sleep-Schutz. Produktionshelper
  `bleSessionExpired` prüft Halbintervall, erhält strikte10sRX/30sTX-Grenzen und
  echten millisWrap. Neuer nativerTest zuerstRED auf alterLogik, danachGREEN;
  vollständige20native Programme grün. Nach exaktgeprüftem Fixflashprnsjyfe echte
  hello/auth1/read-Antwort1268Bytes übertragen, späterbeiDecoderlauf erneut.
  KeinegeändertenAuthregeln/Bibliotheken undkeinePasswort-/Proofdaten imTrace.
  KeinpauschalerFix allerälterenRadio-/Dateifehler. Quellen:
  `docs/testprotokoll-ble-verbindung-2026-11-13.md`,
  `docs/serial/2026-11-13-bletrace-phone-attempt.log`,
  `docs/serial/2026-11-13-blefix1-phone-attempt.log`,
  `firmware/host-tests/ble_timeout_test.cpp`.

- **NimBLE2.3.6 + Arduino-Core3.3.12: Init-Panic;2.3.8 behebt ihn auf
  unserem Gerät.** Erster Gesamtflash erreichte SD/Audio/Gauge/AW=1,
  dann Neustartschleife beim Funkstart. Separater Minimaltest ohne SD/Audio
  startet NimBLE nur auf USB-Befehl: mit2.3.6 Abbruch nach „before init“,
  nach Neustart `esp_reset_reason()=4` (Panic); mit identischem Sketch und
  nur Bibliothekswechsel auf2.3.8 init=1/advertising=1 und wiederholte
  Heartbeats. Anschließend Gesamtfirmware mit2.3.8 startet bis in die
  Hauptschleife, BLE-Modus und Konfiguration gesund gemeldet.
  Hersteller bestätigt Init-Crash mit Core3.3.7+ im
  [2.3.8-Changelog](https://github.com/h2zero/NimBLE-Arduino/blob/2.3.8/CHANGELOG.md),
  [Fix1090](https://github.com/h2zero/NimBLE-Arduino/pull/1090),
  [ESP32-S3-Fehlerbericht12375](https://github.com/espressif/arduino-esp32/issues/12375).
  Eigene Rohlogs/Builds: `docs/testprotokoll-gesamtfirmware-2026-11-11.md`.
  Init/Advertising-Status ist noch keine erfolgreiche GATT-/PWA-Verbindung.
- **Xtensa-IRAM-ISR als Klassen-Inlinefunktion kann beim Linken scheitern.**
  Eigener Gesamtbuild meldete l32r „literal placed after use“ für Encoder-
  Callback. Deklaration in Klasse, IRAM-Definition außerhalb im einzelnen
  Sketch-TU behebt den Buildfehler; Interrupt-Algorithmus unverändert.
  Nicht blind IRAM entfernen, nur weil der Linker dann eventuell grün wird.
- **Arduino-CLI-Abhängigkeiten können zuvor explizit gepinnte Libraries
  anheben.** Isolierter Installer setzte GFX1.12.6, nach Installation der
  übrigen Dependencies stand1.13.0 in der Liste. Abschließende erneute
  Installation aller expliziten Pins mit `--no-deps` korrigiert den Stand;
  `build.py` prüft exakte Versionen weiter vor dem Build.

## 3D-Druck / Einzel-Mounts / OpenSCAD

- **PN532: Außenfoto, sichtbare PCB-Seite und axiale Schichtung gemeinsam prüfen
  (Nutzerfotos und eigene digitale Prüfung, 10.11.2026).** Der Entwurf vom
  06.11. deutete die Deckel-Außenseite mit sichtbaren Buttonkappen als innen.
  Passende Anschlusskanten allein genügten nicht: Das Gitter lag zwischen
  Glas und Elektronik. Bestätigter Sollstand: Bauteile zum Glas, vier Anschlüsse
  links, acht oben, Löcher obenlinks/untenrechts; Gitter und lange Stifte nach
  innen. Die Vorder-/Rückseitenfotos unterscheiden Lötenden von langen Steckern.
  Die untere Holzlasche bleibt unten und wandert nach rechts; sie wird nicht
  an die rechte Kante oder zusammen mit der anderen nach links verlegt.
  Eine Außenreferenz verlangt auch eine passende CNC-Transformation, ohne
  die asymmetrische Wellenkontur zu spiegeln. Quellen: dauerhaft gesicherte
  [Ist-/Sollfotos](cad/pn532/photo-correction-2026-11-10/README.md),
  `3d-print/mounts/pn532-mount/README.md` und echte Rohprüfungen unter
  `3d-print/mounts/pn532-mount/logs/photo-exterior/`.
  Fünf Node-Tests und 53 Solid-Prüfungen bestanden; Kopf-/SMD-Toleranz bleibt
  OPEN. Die vorläufigen 5,5 mm Glasabstand beruhen auf einer ungemessenen
  5-mm-SMD-Hülle plus 0,5 mm Nennreserve, nicht auf den rückwärtigen Steckern
  und nicht auf einer realen Höhenmessung. Keine Druck-/Passungs-/RF-Abnahme.

- **NeoPixel: neue reale Kopfprobe ersetzt keine erfundenen Maße (07.11.2026).**
  Nutzer bestätigt kleine M2,5×12-Köpfe von oben am realen PCB; alte Konflikte
  nominaler M2-Hüllen gegen angenommene LED-XY sind für diese Auswahl überholt.
  Keine Kopfkontur erfinden oder Bauteile zum PASS verschieben. Aktueller
  Halter mit RX-M2,5×5,7 von oben bei unveränderter PCB-Ebene14,77: lokale
  Ø8-Pfosten und Ø4-Aufnahmen6,7 tief, vollständig offene Ø2,8-Kanäle.
  Gegenprobe mit künstlichem Kanalboden und Vorgänger-STL verlangt echte
  Kollision; Differenzkörper prüfen unveränderte Form außerhalb zweier Pfosten.
  Quelle: Nutzerbestätigung, Mount-README und `logs/insert-check.log`.
  Kein eigener physischer Test, keine neue numerische Kopf-/Glasfreigabe.


- **Größerer Außenfalz kann die Schraubenspitzenreserve reduzieren, obwohl
  Druckteil und Durchbruch gleich bleiben (eigene digitale Prüfung,21.10.2026).**
  Bestätigter Wellenfalz4–10 mm überdeckt die PN532-Holzschraube(−10;20,2)
  und NeoPixel(34;19,9) in XY. Bei12-mm-Holz,3-mm-Falztiefe und nominal8,5 mm
  Holzeingriff der3×12-Schrauben bleiben dort nur0,5 mm bis zum Falzboden,
  nicht die bisherigen3,5 mm bis zur unvertieften Außenfläche. Reale
  Schrauben-/Senkungs-/Holztoleranzen sind nicht enthalten. Deshalb neue
  Schraubenlänge/Befestigung abstimmen und Halt am Reststück prüfen, nicht
  aus „STL unverändert“ eine Befestigungsfreigabe ableiten. Quelle:
  `3d-print/mounts/common/check_wave.py`, je Modul `logs/wave-cnc-check.log`
  und `3d-print/mounts/common/README.md`. Keine physische Messung/Freigabe.

- **Gitterzellen am Rand begrenzen, sonst fehlt der Abschlusssteg (eigener
  PN532-STL-Test, 21.10.2026).** Unbegrenzte4-mm-Zellen im6-mm-Raster schnitten
  die rechte/obere Basiskante auf: sichtbare Randzähne trotz geschlossener,
  zusammenhängender STL. Zell-Ausschnitte jetzt mit einer um2 mm verkleinerten
  Außenkontur schneiden, bevor sie vom Boden abgezogen werden. So bleibt ein
  flacher Randsteg, keine Gehäusewand. Neuer unabhängiger Fehlvolumen-Test
  fordert vier solide Randstreifen in der tatsächlichen STL; vorige Version
  fiel mit83,016275 mm³ fehlendem Material korrekt durch. Mesh-Manifoldness
  allein prüft also nicht den gewünschten Randabschluss. Quelle:
  `3d-print/mounts/pn532-mount/pn532_mount.scad`, `assembly.scad`,
  `logs/revision-rim-brace-red.log` und `docs/testprotokoll-pn532-mount.md`.

- **NeoPixel-Messabgleich: Lochdurchmesser ändert den Kopf-Spielraum
  (Nutzermaße und eigener digitaler Test,21.10.2026).** Reales PCB54×9,9,
  LöcherØ3 statt ReferenzØ2,2, Raster26 statt25,4 mm. Bei beibehaltenem M2
  reserviert die neue Kopfhülle0,5 statt0,2 mm radial. Sowohl nominale
  Ø3/Höhe2-Köpfe als auch deren Spielraumhülle schneiden die weiterhin nur
  referenzbasierten LED-Positionen. Kein Beweis einer realen Kollision,
  aber ausdrücklich keine aktuelle Kopf-Freigabe aus dem alten PASS ableiten.
  → Hüllentest als OPEN/BLOCKED ausweisen; reale Bauteil-/Kopfmaße prüfen,
  nicht die angenommenen LED-Positionen zum Erzielen eines PASS verschieben.
  Die nachfolgende Kopfregel vom15.10. gilt nur der alten Referenzgeometrie.
  Quelle: `docs/cad/neopixel-stick/measurement-2026-10-21/`, aktuelles
  `3d-print/mounts/neopixel-stick-mount/geometry.scad`, `check_fit.py` und
  `logs/fit-check.log`.

- **PN532: Lasche verlegen heißt auch Kabelweg neu prüfen (eigene digitale
  Solid-Tests, 21.10.2026).** Beim Verlegen der Holzlasche nach links schnitt
  ihr erster Stützsteg die angenommene I2C-Steckerhülle (42,021 mm³).
  Nach deren Freistellung blieb eine Kollision mit der tiefer liegenden
  Kabelhülle (23,040 mm³). Im damaligen Zwischenstand Stützsteg bei y=24…30, diagonaler Arm auf
  Laschenhöhe; Stecker- und Kabelweg im neuen Solid-Test frei.
  **Spätere Nutzerkorrektur derselben Session:** Die linke Anschlussseite
  war falsch, echte Pins sitzen oben. Stecker-/Kabel-/Zugentlastungsmodell
  daraufhin nach oben verlegt und Tests neu ausgeführt. Der frühere PASS
  bestätigte nur die falsche angenommene Hülle, nicht deren reale Position.
  Abschließend konnte die linke Anbindung deshalb auf Nutzerwunsch gerade
  werden (Stützsteg y=17,2…23,2); aktueller Stand im Mount-README.
  → Nicht nur die Schraublasche verschieben: Stütze und niedrigen Kabelweg
  separat gegen die reale Druck-STL prüfen. Die Hüllen sind weiterhin
  Annahmen, kein Nachweis realer Dupont-Freiheit oder Festigkeit.
  Quellen: `3d-print/mounts/pn532-mount/pn532_mount.scad`, `check_fit.py`,
  `logs/revision-before-connector-fix.log`, `logs/revision-before-cable-fix.log`
  und aktuelle `logs/fit-check.log` im selben Ordner.

- **NeoPixel: Schraubenkopf gegen LED-Ecken prüfen, nicht nur PCB-Bohrung
  (eigener digitaler CAD-Test, 15.10.2026).** Beim vom Nutzer akzeptierten
  Adafruit-1426-v2-Referenzboard liegen Ø2,2-Montagelöcher bei y=8,128 und
  5×5-LED-Zentren auf y=3,81. Ein Ø4-mm-Kopf überschneidet die benachbarten
  LED-Ecken im Solid-Test um zusammen 0,030518 mm³. Ø3,8 ist zwar nominal
  kollisionsfrei, scheitert aber an der nachträglichen Toleranzprüfung mit
  0,2 mm radialem Schraubenspiel und 0,1 mm XY-Hüllenreserve pro Bauteilseite
  (0,648703 mm³). Aktuelle Kopfvorgabe deshalb max. Ø3,0 / Höhe 2 mm;
  konkreten Schraubentyp noch verifizieren, keine pauschale Normteilfreigabe.
  Muttersitztiefe von 2,2 auf 3 mm erhöht für mehr Gewindereserve; eigenes
  angenommenes Worst-Case-Budget im Test. M2×16 mit rückseitiger M2-Mutter ersetzt hier M2,5-
  ruthex, ohne PCB-Löcher aufzubohren. Keine breiten Scheiben dazunehmen.
  → Kopfhülle als eigenen Vollkörper gegen LEDs/SMD prüfen. Reale Maße,
  Toleranzen und Druck-/Lastfreigabe bleiben offen, keine universelle Kopfmaß-
  Regel für andere Platinen. Quelle: `docs/cad/neopixel-stick/`,
  `3d-print/mounts/neopixel-stick-mount/README.md` und `check_fit.py`.

- **AW9523: enge Loch-/Pinabstände erfordern keine dünne Einsatzwand
  (erneute Original-PCB-Auswertung und eigener CAD-Neuaufbau, 09.10.2026).**
  Vier Ø-2,5-Montagebohrungen, nächste Pins 3,81 mm entfernt. Ein breiter
  Pfosten bis zur PCB-Unterseite überschneidet mögliche Löt-/Pinbereiche.
  Die alte Behauptung „kein coaxialer Heat-Set-Pfosten ohne Freistich“ war
  zu pauschal: **Höhenstaffelung** löst die Kollision im neuen Entwurf.
  Ø-8,2-Gewindebereich endet 4 mm unter PCB; oben Ø-4,6-Auflage. Einsätze
  von unten, volle 1,8-mm-Wand um max. Einsatz-Ø 4,6; 0,41 mm nominale
  obere Freigängigkeit bei angenommener Lot-Hülle r=1,1. Pin-/Lot-Hüllen
  sind Entwurfsgrenzen, keine gemessene Hardware. Unterseiten-Einsätze
  weichen vom bündigen Obermontage-Wunsch ab und brauchen Nutzer-OK.
  Vorgänger mit 0,61-mm-Wand vom Nutzer verworfen und archiviert, niemals
  als freigegebene Konstruktion verwenden. **Zusätzlicher Quellenfehler
  korrigiert:** Layer-20-Ecken enthalten curve=90, also Radius 2,54 mm,
  keine Fasen. Quellenkopie/Pad-Rotationsprüfung und neue STL-Rohlogs in
  `docs/cad/2026-10-09-aw9523-redesign/`; Prüfstand in
  `docs/testprotokoll-aw9523-mount.md`. Kein physischer Passungsnachweis.

- **Ein Boden mit Ausschnitten ist nicht automatisch das gewünschte Gitter
  (Nutzer-Sichtprüfung, 09.10.2026).** Der Vorgänger war ein Rahmen mit
  unregelmäßigen Öffnungen und erhöhter L-Auflage und wurde ausdrücklich
  abgelehnt. Neuaufbau mit regelmäßigem 4-mm-Zellraster/2-mm-Rippen und
  einzelnen Pfosten wurde nach Senkkopf-Anpassung ausdrücklich gelobt.
  → Bestätigte Form beibehalten, nicht den verworfenen Entwurf schrittweise
  reparieren. Lokale Pads sind erlaubt; Raster bleibt die Grundstruktur.
  Quelle: Nutzerentscheidungen `hardware/gehaeuse-konzept.md`,
  aktuelle/archivierte Bilder in `3d-print/mounts/stepup-mount/`.

- **Einbauzeichnung statt Einsatz-Außenmaß/STEP-Kontrollpunkten
  (Herstellerprüfung, 09.10.2026).** ruthex RX-M2,5×5,7: Einbauloch
  **Ø 4,0 mm**, Mindesttiefe **L + 1 = 6,7 mm**, Mindestwand **1,6 mm**
  radial. Einsatz-Maximal-Ø 4,6 mm ist nicht der Einbauloch-Ø. Die alten
  Ø-4,2-/5,8-mm-Pocketwerte waren nicht hergeleitet und bleiben verworfen.
  → Bei neuen Pfosten diese Herstellerwerte verwenden; Einschmelzpassung
  trotzdem zunächst am Probestück mit realem Material/Druckprofil prüfen.
  Quelle: [ruthex-Maßtabelle mit Einbauzeichnung](https://cdn.shopify.com/s/files/1/0567/7019/9760/files/1Tabelle.PT05_eb2a30fa-5c34-46f8-b557-a6c432354560.jpg?v=1748341911),
  `docs/kernwerte.md`, `docs/testprotokoll-stepup-mount.md`.

- **PCB-Kontur und Bohrwert direkt lesen; Foto ersetzt keine Überstandsmessung
  (Herstellerprüfung, 09.10.2026).** Originale MiniBoost-Eagle-Datei hat
  11,43 × 17,78 mm Kontur und genau ein Montageloch; tatsächliches
  Package-Pad `drill="2.5"` bestätigt Ø 2,5 mm. Unterseitenfoto zeigt keine
  aufgesetzten Bauteile, aber keine am Boxbert-Modul angelöteten Pins.
  → Herstellerfotos selbst recherchieren, PCB-`drill` und Koordinaten
  auswerten. Für den AW9523 weder MiniBoost-Maße noch M2,5-Kompatibilität
  aus Wiederholung ableiten. 8-mm-Luftreserve ist keine gemessene Lötfreiheit.
  Quellen: [Adafruit-PCB](https://github.com/adafruit/Adafruit-TPS61023-PCB),
  [Unterseitenfoto](https://cdn-shop.adafruit.com/970x728/4654-08.jpg),
  `docs/testprotokoll-stepup-mount.md`.

- **Gleich hohe Pfosten können versehentlich miteinander verschmelzen
  (eigene CAD-Prüfung, 09.10.2026).** Ein früher Zwischenstand setzte den
  hinteren Ø-2,8-mm-Stützpfosten bei PCB-y=11: Abstand zum Ø-8,2-mm-
  Schraubpfosten nur ca. 5,30 mm bei Radien-Summe 5,50 mm, also Überlappung.
  Stützpunkte neu bei y=6,5/10; kleinster Zylinderabstand nun ca. 0,63 mm,
  zwischen Stützpfosten 0,7 mm. Lokale Fußpads dürfen verbunden sein,
  die oberen Pfosten sollen getrennt stehen.
  → Zentrumabstände gegen Radien prüfen, im SCAD Assertions und in der STL
  Luft-Punktprüfungen verwenden; nicht nur hübsche Isoansicht betrachten.
  Quelle: eigener CAD-Zwischenvergleich; aktuelle Parameter/Assertions in
  `stepup_mount.scad`, Prüfprotokoll und `check_mesh.py` im Mount-Ordner.

- **OpenSCAD „Manifold / NoError“ reicht nicht für die exportierte STL
  (eigener digitaler Befund, 09.10.2026).** Im zunächst exportierten
  Manifold-Binär-STL kollabierten Dreiecke an fast deckungsgleichen
  Kreis-/Fußkanten zu Nullflächen, trotz erfolgreicher CAD-Meldung.
  Durchgehende Pfostenkerne, radial 0,2 mm größere ebene Pads als konische
  Füße und endgültiger CGAL-Export lieferten eine sauber geprüfte STL.
  → Nicht nur Renderstatus prüfen: tatsächliche Binär-STL auf winzige/
  degenerierte Dreiecke, Kantenorientierung, Zusammenhang und Bounds
  prüfen. Fehler nicht durch bloßes Verschweigen oder Mesh-Reparatur
  überdecken. Befund gilt für diesen Aufbau/Toolstand, nicht pauschal
  als Aussage, dass jeder Manifold-Export defekt sei.
  Quelle: `docs/testprotokoll-stepup-mount.md`, erfolgreiche Rohlogs
  `docs/cad/2026-10-09-stepup/` und `senkkopf/`, `check_mesh.py`.

- **Senkkopf braucht lokal Material — nicht den ganzen Gitterboden verdicken
  (Konstruktion/Rechnung, 09.10.2026; kein physischer Test).** Nutzer wählt
  3 × 12 mm Senkkopf-Holzschrauben in 12-mm-Pappel. Im 2-mm-Boden ließe
  eine Ø-6,2-/90°-Senkung bei Ø-3,2-Durchgang nur 0,5 mm Restmaterial.
  Lokales 3,5-mm-Polster lässt unter 1,5-mm-Senkung wieder 2 mm stehen.
  Länge bei Senkkopf inklusive Kopf: nominal 8,5 mm Holzeingriff und
  3,5 mm Reserve bei bündigem Kopf. Kopf kann tiefer sitzen; keine reale
  Sicherheitsfreigabe aus dieser Rechnung ableiten.
  → Nur Schraubpolster erhöhen; Holzschraube nicht mit M3-Gewinde verwechseln.
  Konkrete Kopfgeometrie, Ist-Holzstärke, Vorbohrung und Halt am Reststück
  prüfen, von Hand anziehen, Tiefe begrenzen.
  Quellen: Nutzerentscheidung `hardware/gehaeuse-konzept.md`, Rechnung/
  Geometrieprüfungen im Senkkopf-Nachtrag des Testprotokolls; Kopf-Ø-
  Referenz [SPAX-Tabelle beim Händler](https://1aschrauben.de/mediafiles/Sonstiges/Spax/KopfdurchmesserSPAX-Schrauben.pdf).

- **Transparente PCB-Vorschau: Kontaktflächen flackern, Dummies nicht exportieren
  (eigene Sichtprüfung, 09.10.2026).** Exakt deckungsgleiche PCB-Unterseite
  und Pfostenoberkanten erzeugten sichtbare Streifen. 0,03 mm reiner
  Anzeigeversatz beseitigte sie, ohne Mountgeometrie zu ändern. Symbolischer
  Einsatz-Dummy ist zur kollisionsfreien Anzeige schlanker als real.
  → Anzeigeannahmen benennen, nicht als mechanische Toleranz/Messung nutzen.
  Dummies mit `$preview` schützen; STL nur Mount. Bilder mit
  `QT_QPA_PLATFORM=offscreen`/`--preview`, STL mit CGAL reproduziert.
  Quellen: aktuelles SCAD/`render.sh`/Bilder, CAD-Testprotokoll.

- **Prüfskript und Ein-Loch-Lösung sind modulspezifisch
  (Übergabe, 09.10.2026).** Das Step-Up-Prüfskript hat feste STL-Datei,
  Bounds und Prüfkoordinaten. Unverändert weiterverwendet würde es den
  Step-Up statt eines neuen Expanders prüfen. Dessen zwei mittige massive
  Stützpfosten sind ein Workaround für genau ein Montageloch, keine
  allgemeine Vorgabe für Boards mit mehreren Löchern.
  → Für jedes Modul eigenes CAD/STL und passende Prüfungen/Logs; vorhandene
  PCB-Montagepunkte nutzen. Reine Auflagen sind keine Verdrehsicherung,
  Kabel/Nachbarmodule keine Halterungen. Neue Session: Übergabe lesen.
  Quellen: `check_mesh.py`, `hardware/gehaeuse-konzept.md`,
  `docs/mounts-weiterarbeit.md`.

## Projekt-Referenzen (nicht nur lesen, sondern benutzen)

- **[ESPuino](https://github.com/joker-mik/ESPuino)** — inkl. wertvoller
  Konfig-Flags wie `SD_NOT_MANDATORY_ENABLE` (startet ohne SD-Karte zum
  Debuggen). Heißt für Boxbert: Beim Firmware-Bau an ähnliche Debug-Flags
  denken (z. B. „audio ohne NFC testen", „NFC ohne SD testen").
- **[Tonuino-ESP32-I2S](https://github.com/mariolukas/Tonuino-ESP32-I2S)** —
  die I2S-Variante des Tonuino-Konzepts; Wertfrei archivieren als
  Referenz für Button-NFC-Playlist-Logik.

---

## Noch offen / später recherchieren

- Erfahrungswerte zu TPS61023-Boost am ESP32 (wir haben ihn, Community-
  Threads dazu sind dünn — beim eigenen Test dokumentieren und hier
  ergänzen).
- 44-mm-Button-LEDs an 12 V: Foren-Erfahrungswerte, ob sie an 5 V „irgendwas
  schwach glimmen" oder komplett dunkel bleiben — wir testen selbst und
  tragen es hier nach (besser als fremde Spekulation).
- React-PWA + ESP32-Webserver: Upload-Chunks, Bootstrap-Größe, Offline-
  Verhalten — recherchieren, wenn Etappe 5 ansteht (jetzt zu früh).
