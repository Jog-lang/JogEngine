#version 450

// SDL_GPU SPIR-V fragment shader (Vulkan backend).
// Fragment samplers: set=2 binding=N.
// Fragment uniforms: set=3 binding=N (PushGPUFragmentUniformData).

layout(location = 0) in vec2 frag_uv;
layout(location = 1) in vec3 frag_normal;
layout(location = 2) in vec3 frag_world_pos;

layout(set = 2, binding = 0) uniform sampler2D tex;

layout(set = 3, binding = 0) uniform FragLight {
    vec4 ambient;     // rgb ambient, w unused
    vec4 light_dir;   // xyz direction toward light, w unused
    vec4 light_color; // rgb directional color, w unused
    vec4 glow_pos;    // xyz character glow center, w intensity
    vec4 glow_param;  // xyz glow rgb, w radius
};

layout(location = 0) out vec4 fragColor;

void main() {
    vec3 N = normalize(frag_normal);
    vec3 L = normalize(light_dir.xyz);
    float ndotl = max(dot(N, L), 0.0);
    vec4 albedo = texture(tex, frag_uv);
    vec3 lit = ambient.rgb + light_color.rgb * ndotl;
    // Soft character glow (distance falloff).
    float radius = max(glow_param.w, 0.001);
    float dist = length(frag_world_pos - glow_pos.xyz);
    float glow = glow_pos.w * clamp(1.0 - dist / radius, 0.0, 1.0);
    lit += glow_param.rgb * glow;
    fragColor = vec4(albedo.rgb * lit, albedo.a);
}
