shader_type spatial;
render_mode world_vertex_coords;
#include "toon.gdshaderinc"
#include "ground.gdshaderinc"
varying vec3 wp;
void vertex() { VERTEX.y = ground(VERTEX.xz); wp = VERTEX; }
void fragment() {
	vec2 e = vec2(.75, 0.);
	vec3 n = normalize(vec3(ground(wp.xz - e.xy) - ground(wp.xz + e.xy), 1.5, ground(wp.xz - e.yx) - ground(wp.xz + e.yx)));
	vec2 uv = map_uv(wp.xz); vec4 s = texture(splat_map, uv), b = texture(biome_map, uv);
	vec4 t1 = texture(noise_map, wp.xz * .16), t2 = texture(noise_map, wp.xz * .035 + .3), t3 = texture(noise_map, wp.xz * .55);
	vec3 c = turf(wp.xz, s, b) * (.62 + .5 * t1.b + .25 * (t3.a - .5));
	vec3 litter = mix(vec3(.16, .10, .05), vec3(.27, .17, .07), t1.r); c = mix(c, litter, s.a * smoothstep(.50, .62, t2.r + .2 * (t1.b - .5)) * .8);
	c = mix(c, vec3(.22, .17, .10) * (.7 + .6 * t1.r), b.r * smoothstep(.45, .6, t2.g * .4 + t2.r * .7) * .7);
	vec3 dirt = mix(vec3(.215, .125, .065), vec3(.36, .235, .125), t1.r * .6 + t2.r * .5); dirt = mix(dirt, vec3(.40, .35, .30) * (.75 + .5 * t3.b), smoothstep(.20, .34, t3.g) * .10);
	c = mix(c, dirt, smoothstep(.30, .62, s.r + (t1.b - .5) * .5));
	vec3 sand = mix(vec3(.50, .37, .20), vec3(.72, .58, .35), t1.r * .5 + t2.r * .5); c = mix(c, sand, smoothstep(.25, .65, s.b + (t1.b - .5) * .25));
	c = mix(c, vec3(.34, .29, .20) * (.7 + .5 * t1.r), smoothstep(.15, -.5, wp.y));
	// cliffs: triplanar strata with painted edges
	float steep = 1. - n.y; vec3 w = pow(abs(n), vec3(5.)); w /= w.x + w.y + w.z;
	vec4 rx = texture(noise_map, wp.zy * vec2(.07, .11)), rz = texture(noise_map, wp.xy * vec2(.07, .11)), ry = t2; vec4 r = rx * w.x + ry * w.y + rz * w.z;
	vec3 rock = mix(vec3(.135, .125, .17), vec3(.33, .30, .34), r.r * .75 + r.b * .35); rock *= mix(.62, 1.12, smoothstep(.02, .16, r.g)); rock = mix(rock, vec3(.43, .39, .40), smoothstep(.62, .8, r.b) * .4);
	float k = smoothstep(.20, .32, steep + (r.b - .5) * .16 + b.g * .05); c = mix(c, rock, k);
	ALBEDO = c * (1. - .3 * wetness); NORMAL = normalize((VIEW_MATRIX * vec4(n + (vec3(t1.b, .5, t1.r) - .5) * vec3(.35, 0., .35) * mix(.6, 1.4, k), 0.)).xyz);
	ROUGHNESS = mix(.95, .45, max(wetness * .7, smoothstep(.35, .0, wp.y) * .7)); SPECULAR = .25; AO = mix(1., .75, k * (1. - smoothstep(.0, .2, r.g))); AO_LIGHT_AFFECT = .4;
}
#include "light.gdshaderinc"
