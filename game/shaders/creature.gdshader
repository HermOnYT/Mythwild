shader_type spatial;
render_mode cull_disabled;
#include "toon.gdshaderinc"
uniform bool textured = false;
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D orm_tex : filter_linear_mipmap_anisotropic;
uniform float hue = 0.;
uniform float sparkle = 0.;
uniform vec4 flash : source_color = vec4(1, 1, 1, 0);
uniform float dissolve = 0.;
uniform vec3 dissolve_color : source_color = vec3(1., .78, .3);
uniform float glow = 2.2;
varying vec3 wpos;

vec3 shift(vec3 c, float a) {
	const vec3 k = vec3(.57735); a *= TAU;
	return max(c * cos(a) + cross(k, c) * sin(a) + k * dot(k, c) * (1. - cos(a)), 0.);
}
void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.)).xyz; }
void fragment() {
	vec3 c; float rough, em, ao = 1.;
	if (textured) {
		vec3 orm = texture(orm_tex, UV).rgb;
		c = texture(albedo_tex, UV).rgb; rough = orm.g; em = orm.b; ao = mix(1., orm.r, .6);
		NORMAL_MAP = texture(normal_tex, UV).rgb; NORMAL_MAP_DEPTH = .8;
	} else { c = COLOR.rgb; em = UV.x; rough = UV.y; }
	if (hue != 0.) c = shift(c, hue);
	c = mix(vec3(dot(c, vec3(.3, .6, .1))), c, 1.12);
	if (dissolve > 0.) {
		float n = vnoise(wpos * 9.) * .7 + vnoise(wpos * 23.) * .3;
		if (n < dissolve * 1.08 - .04) discard;
		float e = 1. - smoothstep(0., .14, n - dissolve * 1.08 + .04);
		EMISSION += dissolve_color * e * 6.;
	}
	float rim = pow(1. - clamp(dot(NORMAL, VIEW), 0., 1.), 3.2);
	ALBEDO = mix(c, flash.rgb, flash.a);
	ROUGHNESS = rough; AO = ao; AO_LIGHT_AFFECT = .35; SPECULAR = .4;
	EMISSION += c * em * glow + flash.rgb * flash.a * 1.5 + c * rim * (.22 - .12 * night);
	if (sparkle > 0.) EMISSION += vec3(1., .9, .7) * step(.985, vnoise(floor(wpos * 34.) + floor(TIME * 5.))) * 5. * sparkle;
	BACKLIGHT = c * .12;
}
#include "light.gdshaderinc"
