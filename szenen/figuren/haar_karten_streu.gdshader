// Haarkarten mit gestreuter Deckung (Alpha Hash; Vergleich Phase 2.2, braucht TAA).
shader_type spatial;
render_mode cull_disabled;
#define HAAR_STREU
#include "res://szenen/figuren/haar_karten_kern.gdshaderinc"
