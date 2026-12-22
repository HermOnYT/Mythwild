// Mythwild's shared look: soft two-step diffuse, painted highlight, no grey terminators.
global uniform float wind_time;
global uniform float wind_power;
global uniform vec3 player_pos;
global uniform float wetness;
global uniform float night;
global uniform vec4 arena;  // xyz centre, w radius: plants duck here so battles stay readable
float ducked(vec2 xz) { return arena.w > 0. ? mix(.36, 1., smoothstep(arena.w * .75, arena.w, distance(xz, arena.xz))) : 1.; }

float hash12(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float hash13(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
float vnoise(vec3 p) {
	vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
	return mix(mix(mix(hash13(i), hash13(i + vec3(1, 0, 0)), f.x), mix(hash13(i + vec3(0, 1, 0)), hash13(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(hash13(i + vec3(0, 0, 1)), hash13(i + vec3(1, 0, 1)), f.x), mix(hash13(i + vec3(0, 1, 1)), hash13(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}
vec2 gust(vec2 xz) {
	float g = sin(xz.x * .07 + wind_time * 1.1) * .5 + sin(xz.y * .11 + xz.x * .03 + wind_time * 1.7) * .5;
	return vec2(.8, .45) * (g * .6 + .55 + .25 * sin(wind_time * 3.1 + xz.x * .9 + xz.y * .7)) * wind_power;
}
