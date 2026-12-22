shader_type spatial;
render_mode cull_disabled;
// Vertex-painted props. sway > 0 bends the mesh by height, for plants.
#include "toon.gdshaderinc"
uniform float sway = 0.;
uniform float glow = 2.;
uniform float night_glow = 0.;
uniform sampler2D noise_map : repeat_enable, filter_linear_mipmap;
varying vec3 wpos;
varying vec3 wn;
void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.)).xyz;
	if (sway > 0.) {
		vec3 o = MODEL_MATRIX[3].xyz; float h = max(wpos.y - o.y, 0.); float dk = ducked(o.xz); wpos.y -= h * (1. - dk); h *= dk;
		vec2 g = gust(o.xz) * h * h * sway; vec2 a = o.xz - player_pos.xz; float l = length(a);
		g += normalize(a + .001) * smoothstep(1.1, .2, l) * min(h, .7) * step(abs(o.y - player_pos.y), 1.5);
		wpos.xz += g; wpos.y -= dot(g, g) * .4;
		VERTEX = (inverse(MODEL_MATRIX) * vec4(wpos, 1.)).xyz;
	}
	wn = (MODEL_MATRIX * vec4(NORMAL, 0.)).xyz;
}
void fragment() {
	vec3 b = pow(abs(normalize(wn)), vec3(4.)); b /= b.x + b.y + b.z;
	float n = texture(noise_map, wpos.zy * .23).b * b.x + texture(noise_map, wpos.xz * .23).b * b.y + texture(noise_map, wpos.xy * .23).b * b.z;
	vec3 c = COLOR.rgb * (sway > 0. ? 1. : .80 + .40 * n);
	c = mix(vec3(dot(c, vec3(.3, .6, .1))), c, 1.1) * (1. - .25 * wetness);
	ALBEDO = c; ROUGHNESS = mix(UV.y, .3, wetness * .6); SPECULAR = .3;
	EMISSION = COLOR.rgb * UV.x * (glow + night_glow * night);
	if (sway > 0.) BACKLIGHT = c * .5;
}
#include "light.gdshaderinc"
