# Visuelle Prüfung echter Detektions-Annotationen

## Zweck

Die manuelle GitHub-Actions-Workflowdatei
`.github/workflows/annotation-preview.yml` erzeugt eine kleine, lokale Sichtprobe
der Ground-Truth-Bounding-Boxes aus dem Validierungssplit von TrafficSigns-Raw
0.2.0. Der Workflow ist bewusst von jedem Trainingsworkflow getrennt.

Er führt **keine Modellinferenz und kein Training** aus.

## Workflow ausführen

1. Im Repository `TroBo2026/Schild-Pilot-` den Tab **Actions** öffnen.
2. **Real-image annotation preview (no training)** auswählen.
3. **Run workflow** auf dem Branch `main` starten.
4. Eine Stichprobengröße zwischen 1 und 24 angeben; Standard ist 12.
5. Nach erfolgreichem Abschluss das Artefakt
   `schild-pilot-traffic-signs-annotation-preview` herunterladen.
6. `index.html` lokal im Browser öffnen und die Bilder mit den eingezeichneten
   Ground-Truth-Boxen prüfen. Zusätzlich `report.json` und
   `detection_audit.json` lesen.

Der Workflow verwendet ausschließlich den Validierungssplit für die Vorschau.
Der Testsplit wird weder für die Stichprobenauswahl noch für Modell- oder
Schwellenwertentscheidungen verwendet.

## Datenherkunft und Rechte

- Datensatz: TrafficSigns-Raw 0.2.0
- Quelle: https://doi.org/10.5281/zenodo.22052437
- Urheber: Vasile Marian, Yong-Bin Kang und Alexander Buddery
- Lizenz laut Datensatzseite und datensatzspezifischer Archivnotiz:
  Creative Commons Attribution 4.0 International (CC BY 4.0)
- Lizenztext und Attribution werden im Vorschauartefakt als
  `ATTRIBUTION.txt` mitgeliefert.
- Das Archiv wird vor der Extraktion anhand der dokumentierten SHA-256-Prüfsumme
  geprüft. Extrahiert werden nur TrafficSigns-Raw und seine Lizenznotiz.

## Umfang und Datenschutz

Der temporäre GitHub-Runner verarbeitet den versionierten Datensatz und erzeugt
eine kleine Vorschau. Hochgeladen werden ausschließlich:

- bis zu 24 verkleinerte Vorschau-JPEGs aus dem Validierungssplit;
- `index.html` und `report.json`;
- das technische Datensatz-Audit und das Intake-Manifest.

Das vollständige Archiv, der vollständige Datensatz und Modellgewichte werden
nicht als Workflow-Artefakt hochgeladen. Die Vorschau wird nach sieben Tagen
automatisch entfernt. Nutzerfotos werden von diesem Workflow nicht verwendet.

## Was die Sichtprüfung beantworten soll

- Liegt jede Box sichtbar auf dem annotierten Schild?
- Sind Boxen auffällig verschoben, zu groß, zu klein oder abgeschnitten?
- Passen die zwei Quellklassen `Traffic Sign` und `Damaged Traffic Sign` zum
  sichtbaren Inhalt?
- Gibt es mehrere Schilder im Bild, von denen nur einige annotiert sind?
- Sind Bildausrichtung und Koordinatenskalierung plausibel?

Das JSON-Reporting zeigt, welche Kategorien die Stichprobe abdeckt und welche
Kategorien fehlen. Es kann keine semantisch falschen Labels oder fehlenden
Annotationen automatisch erkennen. Dafür ist die manuelle Sichtprüfung nötig.

## Grenzen

TrafficSigns-Raw enthält nur zwei allgemeine Detektionsklassen und seine
geografische Abdeckung ist nicht als global belegt. Ein korrekt gezeichneter
Ground-Truth-Rahmen beweist keine Modellleistung. Die Ergebnisse sind kein
Verkehrszeichen-Klassifikator und keine Fahrassistenz.

Erst nach dokumentierter Sichtprüfung sollten Bild-/Box-Skalierung und
Klassenmapping weiter diagnostiziert werden. Ein neuer Trainingslauf bleibt
bis dahin gesperrt bzw. wird nicht gestartet.

## Ressourcen- und Extraktionsgrenzen (27.11.2026)

Die offizielle Zenodo-Dateiliste weist für das kombinierte Release-Archiv
0.2.0 eine Downloadgröße von 382,7 MB aus. Das Archiv enthält neben
TrafficSigns-Raw weitere Ressourcen; der Workflow lädt deshalb weiterhin das
kombinierte ZIP, extrahiert aber ausschließlich den TrafficSigns-Raw-Unterbaum
und die zugehörige Lizenznotiz. Cityscapes- und COCO-Unterdaten werden nicht
extrahiert.

Vor dem Download gilt eine harte Archivgrenze von 450.000.000 Bytes
(`curl --max-filesize` plus nachgelagerte Größenprüfung). Die Extraktion prüft
vorab und während des Schreibens zusätzlich:

- höchstens 2.000.000.000 Bytes entpackte Daten insgesamt;
- höchstens 100.000.000 Bytes je Datei;
- höchstens 20.000 Dateien;
- keine absoluten Pfade, `..`-Komponenten, Backslashes, symbolischen Links,
  verschlüsselten Einträge oder doppelten Zielpfade;
- nur einen neu angelegten Zielordner; bei einem Extraktionsfehler wird dieser
  wieder entfernt.

Die Extraktionslogik liegt in
`training/extract_traffic_signs_raw.py`; synthetische ZIP-Fixtures prüfen die
Grenzen in `tests/test_safe_archive_extraction.py`. Pillow ist in beiden
betroffenen GitHub-Workflows auf Version 11.3.0 festgelegt.

## Zusätzliche Bildauflösungsgrenze (28.11.2026)

Der COCO-Intake lehnt Rasterbilder mit mehr als 40.000.000 Pixeln ab, bevor
Pillow die Bilddaten verifiziert. Ungültige oder nicht positive Dimensionen
werden ebenfalls abgewiesen. Pillow-eigene
`DecompressionBombError`-Fehler werden in eine verständliche
Intake-Fehlermeldung übersetzt. Das Limit ist eine Ressourcen-Schutzgrenze für
diesen Prototyp, keine Aussage über die maximale sinnvolle Auflösung für alle
künftigen Kameras.

Der Intake ruft die gemeinsame Prüfung aus
`training/image_limits.py` auf. Unit-Tests decken Grenzwert, Überschreitung,
ungültige und boolesche Dimensionen ab.

Die 40-Megapixel-Grenze liegt jetzt zentral in
`training/image_limits.py` und wird sowohl beim COCO-Intake als auch bei der
eigenständigen Vorschauerstellung angewendet. Die Vorschau prüft zusätzlich die
tatsächlichen Bildmaße vor der RGB-Konvertierung; Pillow-
`DecompressionBombError` wird als verständlicher Validierungsfehler gemeldet.

Diese Grenzen sind technische Schutzplanken, keine Garantie für eine
vollständige oder semantisch korrekte Datensatzprüfung. Der manuelle
Vorschau-Workflow wurde am 01.12.2026 erfolgreich ausgeführt; die Ergebnisse
der anschließenden Sichtprüfung sind unten dokumentiert.


## Detektor-Trainingsworkflow: zusätzliche Freigabeschranke (01.12.2026)

Der separate Workflow `.github/workflows/real-image-detector.yml` ist weiterhin
manuell. Zusätzlich wird sein Job nur ausgeführt, wenn der Lauf auf `main`
gestartet wurde und die boolesche Eingabe `confirm_training` ausdrücklich auf
`true` gesetzt ist. Der Standardwert ist `false`; ein versehentlicher Start
führt daher nicht zum Training. Die Annotation-Vorschau bleibt der bevorzugte
nächste Schritt und benötigt diese Trainingsfreigabe nicht.

Der Trainingsworkflow verwendet jetzt dieselben Schutzmaßnahmen wie der
Vorschauworkflow:

- maximal 450.000.000 Bytes Downloadgröße und SHA-256-Prüfung;
- ausschließlich den geprüften `training.extract_traffic_signs_raw`-Extraktor;
- höchstens 2.000.000.000 Bytes entpackte Daten, 100.000.000 Bytes je Datei
  und 20.000 Dateien;
- expliziter Checkout von `main`;
- festgelegte CPU-Paketversionen für Torch, TorchVision und Pillow;
- Upload ausschließlich von JSON-Berichten und Lizenznachweis, keine
  Checkpoints oder Modellgewichte.

Die Workflow-Konfiguration wird durch statische Regressionstests geprüft.
Diese Tests bestätigen die deklarierte Freigabeschranke und die verwendeten
Befehle, führen aber weder GitHub Actions noch Datensatzdownload oder Training
aus. In der Entwicklungsrunde vom 01.12.2026 wurde kein Trainingsworkflow
gestartet. Die Freigabe zur Ausführung bleibt bis zur manuellen Sichtprüfung
der Ground-Truth-Vorschau ausgesetzt.


## Ergebnis der realen Annotation-Vorschau (02.12.2026)

Der manuelle Workflow `Real-image annotation preview (no training)` lief am
01.12.2026 auf `main` erfolgreich durch (Run
[46723379898](https://github.com/TroBo2026/Schild-Pilot-/actions/runs/46723379898)).
Er erzeugte ein Vorschauartefakt mit 12 Bildern aus dem Validierungssplit,
ausgewählt mit Seed 42. Das Artefakt enthält 20 Ground-Truth-Boxen und deckt
beide Quellklassen ab. Es enthält keine Modellvorhersagen.

Das technische Audit war erfolgreich: Train 3.167 Bilder / 6.557 Boxen,
Validation 628 / 1.063 und Test 390 / 629; null Auditfehler, null Warnungen
und keine gefundenen exakten Duplikate zwischen den Splits. Diese Werte prüfen
Dateien, IDs, Box-Geometrie und Split-Duplikate, nicht die inhaltliche Richtigkeit
der Labels.

### Befunde aus der Sichtprüfung der 12 Vorschaubilder

- Die Boxen liegen in mehreren Beispielen plausibel auf sichtbaren Objekten.
  Das ist nur eine Stichprobenbeobachtung und keine vollständige
  Box-Qualitätsbewertung.
- In `preview_008.jpg` ist ein Immobilien-Verkaufsschild („For Sale“) als
  `Traffic Sign` annotiert. Für die Erkennung amtlicher Verkehrszeichen ist
  dies ein klarer semantischer Fehl- bzw. Fremdlabel-Fall.
- In `preview_010.jpg` sind Baustellen-/Zutritts-Informationstafeln als
  `Traffic Sign` markiert. Diese Beispiele zeigen, dass die breite Quellklasse
  nicht zuverlässig zwischen Verkehrszeichen und sonstiger Beschilderung
  unterscheidet.
- In `preview_001.jpg` trägt ein Fahrradsymbol die Klasse
  `Damaged Traffic Sign`; eine Beschädigung ist in der verkleinerten Vorschau
  nicht eindeutig erkennbar. Dieser Fall bleibt unbestätigt und müsste am
  Originalbild geprüft werden.
- Die beiden Klassen `Traffic Sign` und `Damaged Traffic Sign` beschreiben
  keine konkreten Verkehrszeichenarten, Länder oder rechtlichen Bedeutungen.
  Die Stichprobe enthält englischsprachige und nicht-deutsche Beschilderung.

### Konsequenz für die Entwicklung

Der Datensatz ist als Quelle für allgemeine Objekt-/Schildregionen interessant,
aber in der vorliegenden Form nicht als saubere Ground Truth für einen
Verkehrszeichen-Detektor mit rechtlich relevanten Klassen freigegeben. Ein
formal erfolgreiches COCO-Audit darf nicht mit semantischer Datenqualität
gleichgesetzt werden.

Der reale Detektor-Trainingsworkflow bleibt deshalb gesperrt und wurde nicht
gestartet. Vor einem Training braucht es eine größere manuelle Stichprobe mit
Entscheidungen `gültiges Verkehrszeichen`, `sonstige Beschilderung` und
`unklar`, plus eine getrennte Bewertung der Box-Geometrie. Die Originaldaten
und das Testsplit bleiben unverändert; es wurden keine Nutzerfotos verwendet.
