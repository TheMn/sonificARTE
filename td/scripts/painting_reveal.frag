uniform vec4 uLevels;
uniform vec4 uVictory;

out vec4 fragColor;

float maskAt(vec2 uv, vec2 corner)
{
    vec2 q = clamp(uv, vec2(0.002), vec2(0.998)) * 0.5 + corner;
    return texture(sTD2DInputs[2], q).r;
}

void main()
{
    vec2 uv = vUV.st;
    vec4 pale = texture(sTD2DInputs[0], uv);
    vec4 vivid = texture(sTD2DInputs[1], uv);
    vec4 levels = clamp(uLevels, 0.0, 1.0);

    float w = clamp(uVictory.x, 0.0, 1.0);
    w = max(w, maskAt(uv, vec2(0.0, 0.5)) * levels.x);
    w = max(w, maskAt(uv, vec2(0.5, 0.5)) * levels.y);
    w = max(w, maskAt(uv, vec2(0.0, 0.0)) * levels.z);
    w = max(w, maskAt(uv, vec2(0.5, 0.0)) * levels.w);

    fragColor = TDOutputSwizzle(vec4(mix(pale.rgb, vivid.rgb, w), 1.0));
}
