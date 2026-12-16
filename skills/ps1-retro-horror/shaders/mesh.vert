#version 330
// Low-res vertex grid; do not make a new random offset on every frame.
in vec3 in_pos, in_normal, in_tint, in_fx;
in vec2 in_uv;
in float in_layer;
uniform mat4 vp, light_vp;
uniform vec3 eye, ambient, key_pos, key, fill_pos, fill, rim_pos, rim;
uniform vec2 resolution;
uniform float snap;
out vec3 world, normal, tint, fx, bounce, direct;
out vec2 uv;
noperspective out vec2 affine_uv;
flat out int layer;
out vec4 shadow_uv;

vec3 lamp(vec3 p, vec3 w, vec3 n, float falloff) {
    vec3 l=p-w;
    float power=dot(l,l);
    float d=max(dot(n,normalize(l)),0.);
    return vec3(.115+.885*d)/(1.+falloff*power);
}
void main() {
    world=in_pos;
    vec3 n=normalize(in_normal);
    normal=n;
    tint=in_tint;
    uv=in_uv;
    affine_uv=in_uv;
    layer=int(in_layer+.5);
    fx=in_fx;
    vec3 view=normalize(eye-world);
    float edge=pow(1.-clamp(dot(view,n),0.,1.),3.);
    vec3 hemi=ambient*(.87+.28*n.y);
    direct=key*lamp(key_pos,world,n,.125);
    bounce=hemi+fill*lamp(fill_pos,world,n,.12)+rim*lamp(rim_pos,world,n,.18);
    bounce+=rim*edge*.10;
    shadow_uv=light_vp*vec4(world+n*.011,1.);
    vec4 p=vp*vec4(world,1.);
    if (p.w>.05 && snap>0.) {
        vec2 grid=p.xy/p.w*resolution*.5;
        p.xy=mix(grid,floor(grid+.5),snap)*2./resolution*p.w;
    }
    gl_Position=p;
}
