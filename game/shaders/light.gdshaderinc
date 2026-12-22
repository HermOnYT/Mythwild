void light() {
	float n = dot(NORMAL, LIGHT);
	float d = mix(smoothstep(-.25, .75, n), smoothstep(.02, .30, n), .55);
	DIFFUSE_LIGHT += d * ATTENUATION * LIGHT_COLOR / PI;
	float s = pow(max(dot(NORMAL, normalize(VIEW + LIGHT)), 0.), mix(140., 10., ROUGHNESS)) * (1. - ROUGHNESS);
	SPECULAR_LIGHT += smoothstep(.12, .45, s) * .30 * ATTENUATION * LIGHT_COLOR / PI;
}
