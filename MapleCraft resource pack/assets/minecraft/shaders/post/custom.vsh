#version 330
#extension GL_ARB_separate_shader_objects : require

#include <minecraft:globals.glsl>
#include <minecraft:fullscreen_triangle.glsl>

uniform sampler2D VariableSampler;
uniform sampler2D JudgeSampler;

layout(location = 0) out vec2 texCoord;

#define PI 3.1415926535897932384626433832795

#define VAR_FPS_TEST 0.0
#define VAR_FPS 1.0
#define VAR_SHAKE_FRAME 2.0

int getVar(sampler2D tex, float id) {
	vec4 var_color = textureLod(tex, vec2((id + 0.5) * 0.01, 0.0), 0.0);
	return int(var_color.r * 255.0)/4*4096 + int(var_color.g * 255.0)/4*64 + int(var_color.b * 255.0)/4;
}

void main() {
    vec2 position = fullscreen_triangle_position();
    vec2 uv = position * 0.5 + 0.5;

	// ====================================================
	int fps = getVar(VariableSampler, VAR_FPS) * 5 / 4;
	if (fps == 0)
		fps = 60;
	
	vec2 offset = vec2(0.0, 0.0);
	vec2 scaledPos = position;
	int shake_frame = getVar(VariableSampler, VAR_SHAKE_FRAME);
	float anim_time = float(shake_frame) / float(fps);
	if (anim_time > 0.0)
	{
		float second = mod(GameTime * 1200.0, 1.0);
		float r = abs(sin(second * PI * 8.0)) * 0.02;
		float theta = fract(sin(second) * 100000.0) * PI * 2.0;
		offset = vec2(r * cos(theta), r * sin(theta));
		
		if (anim_time < 1.4)
			scaledPos = position * 1.1;
		else
			scaledPos = position * (2.5 - anim_time);
	}
	// ====================================================

    #ifdef RENDERPEARL_DEPTH_IS_ZERO_TO_ONE
    float z = 0.0;
    #else
    float z = -1.0;
    #endif
    gl_Position = vec4(scaledPos + offset, z, 1.0);

    texCoord = uv;
}
