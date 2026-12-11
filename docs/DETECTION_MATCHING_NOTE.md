# Detektionsmetriken: 1:1-Zuordnung (11.12.2026)

Die feste IoU-/Score-Schwellen-Auswertung verwendet jetzt pro Bild eine
Maximum-Cardinality-Zuordnung zwischen Vorhersagen und Ground-Truth-Boxen.
Eine Kante existiert nur, wenn Klassen-ID übereinstimmt und IoU mindestens
die konfigurierte Schwelle erreicht.

Damit wird die Anzahl gültiger 1:1-Treffer maximiert. Ein früher lokaler
Besttreffer kann eine spätere Vorhersage nicht mehr unnötig von ihrer
einzigen passenden Ground-Truth-Box verdrängen.

## Abgrenzung

Das Verfahren ist eine diagnostische Precision-/Recall-/F1-Auswertung an
festen Schwellen. Es ist **kein COCO-mAP-Verfahren** und bildet nicht die
score-geordnete Matching-Spezifikation von COCO Average Precision ab.
Schwellen werden weiterhin ausschließlich auf Validierungsdaten gewählt;
ein separater Testsplit bleibt davon getrennt.

Die Implementierung benötigt keine neue Laufzeitabhängigkeit. Der
Regressionstest verwendet ausschließlich synthetische Boxen; es werden
keine Datensätze, Nutzerfotos oder Modellgewichte benötigt.

## Regressionstest

Der Test konstruiert zwei Ground-Truth-Boxen und zwei Vorhersagen:
Die erste Vorhersage ist mit beiden Boxen kompatibel und hat zu Box A
den höheren IoU; die zweite ist nur mit A kompatibel. Ein greedy
Besttreffer kann nur einen TP erzielen. Die maximale 1:1-Zuordnung
ordnet die erste Vorhersage B und die zweite A zu und erzielt zwei TP.
