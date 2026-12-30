#version 330
#extension GL_ARB_separate_shader_objects : require

#include <minecraft:light.glsl>
#include <minecraft:fog.glsl>
#include <minecraft:dynamictransforms.glsl>
#include <minecraft:projection.glsl>
#include <minecraft:sample_lightmap.glsl>
#include <minecraft:globals.glsl>
#include <minecraft:vsh_util.glsl>

layout(location = 0) in vec3 Position;
layout(location = 1) in vec4 Color;
layout(location = 2) in vec2 UV0;
layout(location = 3) in ivec2 UV1;
layout(location = 4) in ivec2 UV2;
#ifdef GLINT_SPECIAL
layout(location = 5) in vec2 UV3;
#endif
layout(location = 6) in vec3 Normal;

uniform sampler2D Sampler0;
#ifndef OIT_ALPHA_ONLY
uniform sampler2D Sampler2;

layout(location = 0) out float sphericalVertexDistance;
layout(location = 1) out float cylindricalVertexDistance;
#endif
layout(location = 2) out vec4 vertexColor;
layout(location = 3) out vec4 lightColor;
layout(location = 4) out vec4 overlayColor;
layout(location = 5) out vec2 texCoord;
#ifdef GLINT
layout(location = 6) out vec2 texCoordGlint;
#endif

layout(location = 7) out vec3 Pos;
layout(location = 8) out float transition;
layout(location = 9) out float alpha;
layout(location = 10) flat out int isCustom;
layout(location = 11) flat out int isGUI;
layout(location = 12) flat out int isHand;
layout(location = 13) flat out int noshadow;

#include <minecraft:objmc_tools.glsl>

void main() {
    Pos = Position;
    texCoord = UV0;
    lightColor = vec4(1.0);
    overlayColor = vec4(1.0);
    isGUI = 0;
    isHand = 0;
    noshadow = 0;

    #ifndef OIT_ALPHA_ONLY
    lightColor = sample_lightmap(Sampler2, UV2);
    #endif

    // alpha fade in
    if (int(Color.r * 255) == 0 && int(Color.g * 255) == 0 && Color.b < 0.4) {  // pure blue color < 0.4 was not used in any cases
        vertexColor = minecraft_mix_light(Light0_Direction, Light1_Direction, Normal, vec4(1.0));
        alpha = min(Color.b / 0.39215, 1.0); // 100.0 / 255
    } else {
        vertexColor = minecraft_mix_light(Light0_Direction, Light1_Direction, Normal, Color);
        alpha = -1.0;
    }

    //objmc
    #define ENTITY
    #include <minecraft:objmc_main.glsl>

    gl_Position = ProjMat * ModelViewMat * vec4(Pos, 1.0);

    #ifndef OIT_ALPHA_ONLY
    sphericalVertexDistance = fog_spherical_distance(Pos);
    cylindricalVertexDistance = fog_cylindrical_distance(Pos);
    #endif

    #ifdef GLINT
    #ifdef GLINT_SPECIAL
    texCoordGlint = (TextureMat * vec4(UV3, 0.0, 1.0)).xy;
    #else
    texCoordGlint = (TextureMat * vec4(UV0, 0.0, 1.0)).xy;
    #endif
    #endif
}
