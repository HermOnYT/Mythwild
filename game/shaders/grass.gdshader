shader_type spatial;
render_mode cull_disabled, world_vertex_coords;
// One static multimesh that wraps around the camera; height, density and colour come from the terrain maps.
#include "toon.gdshaderinc"
#include "ground.gdshaderinc"
uniform float size = 64.;
uniform float tall = 1.;
uniform float near_fade = 0.;
uniform vec3 centre;
varying float tip;
varying vec3 tint;
void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz; vec2 p = o.xz + floor((centre.xz - o.xz) / size + .5) * size; float r = hash12(p * 3.7);
	vec2 uv = map_uv(p); vec4 b = textureLod(biome_map, uv, 0.), s = textureLod(splat_map, uv, 0.);
	float d = distance(p, centre.xz), k = smoothstep(r * .85, r * .85 + .12, b.a) * smoothstep(size * .5, size * .40, d) * (near_fade > 0. ? smoothstep(near_fade * .7, near_fade, d) : 1.);
	k *= tall * (.65 + .7 * textureLod(noise_map, p * .02, 0.).r + .3 * r) * (1. - .35 * b.g + .25 * b.b);
	k *= ducked(p);
	vec3 v = VERTEX - o; tip = clamp(v.y / .5, 0., 1.); v *= vec3(1.25, k, 1.25) * step(.08, k); float h = v.y;
	vec2 g = gust(p) * h * h * 1.1; vec2 a = p - player_pos.xz; g += normalize(a + .001) * smoothstep(.95, .25, length(a)) * h * 1.1; v.xz += g; v.y -= dot(g, g) * .5;
	VERTEX = vec3(p.x, ground(p) - .03, p.y) + v; NORMAL = normalize(vec3(g.x * .6, 1., g.y * .6));
	tint = turf(p, s, b); tint = mix(tint, tint * vec3(1.35, 1.15, .7), step(.86, r) * .6);
}
void fragment() {
	NORMAL = normalize((VIEW_MATRIX * vec4(0., 1., 0., 0.)).xyz + NORMAL * .25);
	vec3 c = tint * mix(.45, 1.15, tip); ALBEDO = c * (1. - .2 * wetness); ROUGHNESS = mix(.8, .5, wetness); SPECULAR = .1; BACKLIGHT = c * .35 * tip; AO = mix(.5, 1., tip); AO_LIGHT_AFFECT = .4;
}
#include "light.gdshaderinc"
