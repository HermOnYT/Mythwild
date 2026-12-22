shader_type spatial;
render_mode cull_disabled, depth_prepass_alpha;
#include "toon.gdshaderinc"
uniform sampler2D leaf_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform vec3 dark : source_color = vec3(.10, .27, .10);
uniform vec3 mid : source_color = vec3(.27, .50, .13);
uniform vec3 lit : source_color = vec3(.62, .78, .22);
varying vec3 var;
varying float tree;
void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz; var = COLOR.rgb; tree = hash12(floor(o.xz * 7.));
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.)).xyz; float h = max(w.y - o.y, 0.);
	w.xz += gust(o.xz) * min(h * h * .004, .5); w += vec3(sin(wind_time * 2.6 + COLOR.b * 40.), cos(wind_time * 2.1 + COLOR.b * 60.), sin(wind_time * 3.0 + COLOR.b * 25.)) * .05 * wind_power;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(w, 1.)).xyz;
}
void fragment() {
	vec4 t = texture(leaf_tex, UV); ALPHA = t.a; ALPHA_SCISSOR_THRESHOLD = .42;
	if (!FRONT_FACING) NORMAL = -NORMAL;
	float k = var.r * (.55 + .55 * t.r) + (tree - .5) * .16;
	vec3 c = mix(mix(dark, mid, smoothstep(.25, .62, k)), lit, smoothstep(.62, 1.02, k)); c *= mix(vec3(1.06, .97, .9), vec3(.92, 1.03, 1.), var.g);
	ALBEDO = c * (1. - .2 * wetness); ROUGHNESS = .75; SPECULAR = .15; BACKLIGHT = c * .75; AO = mix(.45, 1., smoothstep(.35, .95, var.r)); AO_LIGHT_AFFECT = .5;
}
#include "light.gdshaderinc"
