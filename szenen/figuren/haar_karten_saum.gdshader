// Haarkarten, weicher Saum (zweiter Durchgang nach haar_karten.gdshader): Der Kern zeichnet die dichten Teile der
// Strähnen deckend mit Tiefe; dieser Durchgang legt die dünnen Haare darüber, die der Kern bei der Schwelle abschneidet,
// halbdurchsichtig überblendet und ohne Tiefe zu schreiben (geprüft gegen die Tiefe des Kerns).
shader_type spatial;
render_mode cull_disabled, blend_mix, depth_draw_never;
#define HAAR_SAUM
#include "res://szenen/figuren/haar_karten_kern.gdshaderinc"
