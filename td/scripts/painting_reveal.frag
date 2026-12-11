uniform vec4 uLevels;
uniform vec4 uVictory;

out vec4 fragColor;

void main()
{
    vec2 uv = vUV.st;
    vec4 pale = texture(sTD2DInputs[0], uv);
    vec4 vivid = texture(sTD2DInputs[1], uv);
    vec4 levels = clamp(uLevels, 0.0, 1.0);

    float w = clamp(uVictory.x, 0.0, 1.0);
    w = max(w, texture(sTD2DInputs[2], uv).r * levels.x);
    w = max(w, texture(sTD2DInputs[3], uv).r * levels.y);
    w = max(w, texture(sTD2DInputs[4], uv).r * levels.z);
    w = max(w, texture(sTD2DInputs[5], uv).r * levels.w);

    fragColor = TDOutputSwizzle(vec4(mix(pale.rgb, vivid.rgb, w), 1.0));
}
