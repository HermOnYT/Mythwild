shader_type sky;
uniform vec3 top : source_color = vec3(.10, .34, .72);
uniform vec3 horizon : source_color = vec3(.62, .82, .90);
uniform vec3 cloud : source_color = vec3(1.);
uniform vec3 shade : source_color = vec3(.55, .66, .80);
uniform vec3 sun_col : source_color = vec3(1., .9, .7);
uniform vec3 sun_dir = vec3(0., 1., 0.);
uniform float cover = .45;
uniform float stars = 0.;
uniform sampler2D noise_map : repeat_enable, filter_linear_mipmap;
float h31(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
void sky() {
	vec3 d = EYEDIR; float y = max(d.y, 0.); vec3 c = mix(horizon, top, pow(smoothstep(0., .75, y), .62)); float s = dot(d, sun_dir);
	c += sun_col * (pow(max(s, 0.), 7.) * .22 + pow(max(s, 0.), 90.) * .35) * smoothstep(-.12, .1, d.y);
	if (stars > 0.) {
		vec3 g = floor(d * 170.); float k = h31(g); vec3 f = fract(d * 170.) - .5; c += vec3(.8, .9, 1.) * step(.9965, k) * smoothstep(.45, .0, length(f)) * stars * (.6 + .4 * sin(TIME * 2. + k * 900.)) * smoothstep(0., .25, y) * 1.6;
		float mw = smoothstep(.35, 0., abs(dot(d, normalize(vec3(.6, .35, -.7))))); c += vec3(.16, .18, .34) * mw * texture(noise_map, d.xz * .7).r * stars * .8 * y;
	}
	c += sun_col * smoothstep(.9988, .9994, s) * (stars > .5 ? 1.6 : 9.) * smoothstep(-.02, .02, d.y);
	if (d.y > .012) {
		vec2 p = d.xz / (d.y + .16) * .13; float t = TIME * .0011; float n = texture(noise_map, p + t).r * .62 + texture(noise_map, p * 2.7 - t * 1.6).r * .28 + texture(noise_map, p * 7. + t).r * .12;
		float th = 1. - cover; float m = smoothstep(th * .55 + .27, th * .55 + .37, n); float lit = smoothstep(.0, .22, n - th * .55 - .28 - .10 * texture(noise_map, p * 2.7 - t * 1.6 + sun_dir.xz * .02).r);
		vec3 cc = mix(cloud, shade, lit * .75) + sun_col * pow(max(s, 0.), 5.) * .35; c = mix(c, cc, m * smoothstep(.012, .16, d.y) * .93);
	}
	COLOR = mix(c, horizon * .8, smoothstep(0., -.12, d.y));
}
