shader_type spatial;
render_mode world_vertex_coords;
// Backdrop mountains, displaced in the vertex stage.
#include "toon.gdshaderinc"
uniform sampler2D noise_map : repeat_enable, filter_linear;
varying vec3 wp;
float hill(vec2 p) {
	float r = max(abs(p.x), abs(p.y)); float n = textureLod(noise_map, p * .00055, 0.).r, m = 1. - abs(textureLod(noise_map, p * .0016 + .4, 0.).r * 2. - 1.), k = textureLod(noise_map, p * .006, 0.).r;
	return mix(-30., 26. + (n * 1.5 - .25) * 230. * smoothstep(300., 900., r) + m * 95. * smoothstep(270., 620., r) + k * 26., smoothstep(236., 285., r));
}
void vertex() { VERTEX.y = hill(VERTEX.xz); wp = VERTEX; }
void fragment() {
	vec2 e = vec2(7., 0.); vec3 n = normalize(vec3(hill(wp.xz - e.xy) - hill(wp.xz + e.xy), 14., hill(wp.xz - e.yx) - hill(wp.xz + e.yx))); if (max(abs(wp.x), abs(wp.z)) < 246.) discard;
	float t = texture(noise_map, wp.xz * .02).b; vec3 c = mix(vec3(.10, .25, .09), vec3(.24, .38, .11), t); vec3 r = mix(vec3(.15, .15, .22), vec3(.32, .30, .38), texture(noise_map, vec2(wp.x + wp.z, wp.y * 1.6) * .008).b);
	c = mix(c, r, smoothstep(.76, .62, n.y + (t - .5) * .1)); c = mix(c, vec3(.85, .9, 1.), smoothstep(185., 225., wp.y + t * 40.) * smoothstep(.45, .7, n.y)); ALBEDO = c; NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.)).xyz); ROUGHNESS = 1.; SPECULAR = 0.;
}
#include "light.gdshaderinc"
