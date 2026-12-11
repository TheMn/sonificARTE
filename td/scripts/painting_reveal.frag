// sonificARTE - person-by-person painting reveal (pixel shader of the GLSL TOP `painting`)
//
// Inputs: 0 pale painting (1909), 1 vivid painting (1910), 2..5 masks of persons 1..4
// (td/images/masks/, white = that dancer). Uniforms, set on the Vectors page by
// td/scripts/setup_painting.py:
//   uLevels  = filter1 s0, s1, s2, s3 (how close each visitor is to the screen, 0..1)
//   uVictory = victory (x), 0..1
// The same formula is in tools/make_painting_masks.py (reveal_weight), which is tested.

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

    fragColor = TDOutputSwizzle(mix(pale, vivid, w));
}
