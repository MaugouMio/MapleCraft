#version 330
#extension GL_ARB_separate_shader_objects : require

#ifdef AFFECTED_BY_FOG_AND_LIGHT
#include <minecraft:fog.glsl>
#endif

#include <minecraft:dynamictransforms.glsl>
#include <minecraft:oit.glsl>

uniform sampler2D Sampler0;

#ifdef AFFECTED_BY_FOG_AND_LIGHT
layout(location = 0) in float sphericalVertexDistance;
layout(location = 1) in float cylindricalVertexDistance;
#endif

layout(location = 2) in vec4 vertexColor;
layout(location = 3) in vec2 texCoord0;
layout(location = 4) flat in int isWorld;

#ifndef OIT_ALPHA_ONLY
layout(location = 0) out vec4 fragColor;
#endif

vec4 calculateFinalColor(vec4 color) {
    #ifdef AFFECTED_BY_FOG_AND_LIGHT
    color = apply_fog(color, sphericalVertexDistance, cylindricalVertexDistance, FogEnvironmentalStart, FogEnvironmentalEnd, FogRenderDistanceStart, FogRenderDistanceEnd, FogColor);
    #endif

    #ifdef OIT_ACCUMULATE
    color = sampleColorForAccumulation(color);
    #endif

    return color;
}

void main() {
    // Discard mob HP bar NameTag background boxes (runs in WORLD_SEE_THROUGH where AFFECTED_BY_FOG_AND_LIGHT is not defined).
    // In 26.4.1 BakedSheetGlyph.buildEffect maps the 5x8 WHITE glyph rotated 90 deg onto W x 10, so du/dv = W / 16.
    // "FF" mob HP bar has W ~= 4096 (du/dv ~= 256); idle "2" placeholder has W = 3 (dv/du ~= 5.33); normal glyphs have du/dv == 1.
    if (isWorld == 1 && vertexColor.rgb == vec3(0.0)) {
        float du = length(vec2(dFdx(texCoord0.x), dFdy(texCoord0.x)));
        float dv = length(vec2(dFdx(texCoord0.y), dFdy(texCoord0.y)));
        if (du > dv * 80.0 || dv > du * 4.5) {
            discard;
        }
    }

    #ifdef IS_GRAYSCALE
    vec4 texColor = texture(Sampler0, texCoord0).rrrr;
    #else
    vec4 texColor = texture(Sampler0, texCoord0);
    #endif

    vec4 color = texColor * vertexColor * ColorModulator;

    if (color.a < 0.1) {
        discard;
    }

    #ifdef OIT_ALPHA_ONLY
    executeAlphaOnlyPhase(gl_FragCoord.z, color.a);
    #else
    fragColor = calculateFinalColor(color);
    #endif
}
