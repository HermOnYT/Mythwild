shader_type spatial;
render_mode cull_disabled, depth_draw_always;
#include "toon.gdshaderinc"
#include "ground.gdshaderinc"
uniform sampler2D screen : hint_screen_texture, filter_linear_mipmap, repeat_disable;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.)).xyz; VERTEX.y += (sin(wp.x * .5 + TIME) + sin(wp.z * .7 + TIME * 1.3)) * .02; }
void fragment() {
	float t = TIME; vec2 q = wp.xz; vec2 flow = vec2(.35, .9) * t * .35;
	vec4 a = texture(noise_map, q * .045 - flow * .05), b = texture(noise_map, q * .09 + vec2(-.4, .3) * t * .03 - flow * .04), f = texture(noise_map, q * .13 - flow * .11);
	vec3 n = normalize(vec3((a.r + b.r - 1.) * .34, 1., (a.a * .3 + b.r - .65) * .34)); NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.)).xyz);
	float h = -ground(q); vec2 suv = SCREEN_UV + n.xz * .035 * clamp(h, 0., 1.);
	float dz = texture(depth_tex, suv).r; vec4 vp = INV_PROJECTION_MATRIX * vec4(suv * 2. - 1., dz, 1.); float thick = VERTEX.z - vp.z / vp.w;
	if (thick < 0.) { suv = SCREEN_UV; dz = texture(depth_tex, suv).r; vp = INV_PROJECTION_MATRIX * vec4(suv * 2. - 1., dz, 1.); thick = max(VERTEX.z - vp.z / vp.w, 0.); }
	vec3 below = texture(screen, suv).rgb; float deep = 1. - exp(-thick * .42);
	vec3 body = mix(vec3(.12, .52, .50), vec3(.015, .16, .27), smoothstep(.3, 3.2, h)) * mix(1., .16, night);
	below += below * smoothstep(.10, .0, f.g) * exp(-thick * .7) * 1.6 * (1. - night);  // caustic lines
	float shore = 1. - smoothstep(.02, .55 + .18 * sin(t * .9 + q.x * .35 + q.y * .25), h); float edge = 1. - smoothstep(.0, .28, thick);
	float wave = smoothstep(.62, .72, fract(h * 2.2 + t * .16 + a.r * .6)) * smoothstep(1.1, .25, h) * step(.35, f.b); float streak = smoothstep(.60, .70, f.b * .6 + a.r * .55) * .05;
	float foam = clamp(max(max(shore * smoothstep(.25, .55, f.b + shore * .4), edge * .8), max(wave * .7, streak)), 0., 1.) * mix(1., .3, night);
	float fr = pow(1. - clamp(dot(NORMAL, VIEW), 0., 1.), 4.);
	ALBEDO = mix(body * .45, vec3(.92, .97, .96), foam); EMISSION = below * (1. - deep) * (1. - foam) * vec3(.75, .95, .95) + body * deep * .22 * (1. - foam);
	ROUGHNESS = mix(.10, .8, foam); SPECULAR = .4; METALLIC = 0.; ALPHA = 1.; AO = 1. - .0 * fr;
}
