shader_type spatial;
render_mode cull_disabled;
#include "toon.gdshaderinc"
uniform sampler2D noise_map : repeat_enable, filter_linear_mipmap;
void fragment() {
	float v = UV.y; vec2 u = vec2(UV.x * 1.3, v * .55 - TIME * .42); float a = texture(noise_map, u * vec2(1.5, .5)).b, b = texture(noise_map, u * vec2(3.1, .8) + vec2(.3, -TIME * .2)).r;
	float s = smoothstep(.38, .72, a * .6 + b * .55); float e = smoothstep(0., .16, UV.x + (a - .5) * .2) * smoothstep(1., .84, UV.x - (b - .5) * .2);
	vec3 c = mix(vec3(.16, .52, .62), vec3(.95, .99, 1.), max(s, smoothstep(.8, 1., v + a * .2))); ALBEDO = c; EMISSION = c * .22 * (1. - .85 * night); ROUGHNESS = .5; ALPHA = e * mix(.72, .97, s);
}
#include "light.gdshaderinc"
