uniform sampler2D height_map : filter_linear, repeat_disable;
uniform sampler2D splat_map : filter_linear, repeat_disable;
uniform sampler2D biome_map : filter_linear, repeat_disable;
uniform sampler2D noise_map : repeat_enable, filter_linear_mipmap_anisotropic;
vec2 map_uv(vec2 xz) { return (xz + 256.5) / 513.; }
float ground(vec2 xz) { return textureLod(height_map, map_uv(xz), 0.).r; }
vec3 turf(vec2 xz, vec4 splat, vec4 biome) {
	float a = textureLod(noise_map, xz * .011, 0.).r, b = textureLod(noise_map, xz * .043, 0.).r;
	vec3 c = mix(vec3(.115, .30, .055), vec3(.30, .47, .075), smoothstep(.3, .7, a)); c = mix(c, vec3(.46, .56, .10), smoothstep(.55, .85, b) * .55);
	c = mix(c, vec3(.075, .225, .065), splat.a * .65); c = mix(c, vec3(.30, .32, .10), biome.r * .6); c = mix(c, vec3(.46, .55, .11), biome.b * .5); return mix(c, vec3(.20, .27, .11), biome.g * .7);
}
