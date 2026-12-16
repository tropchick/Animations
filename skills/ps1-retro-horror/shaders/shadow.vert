#version 330
uniform mat4 light_vp;
in vec3 in_pos;
in vec3 in_fx;
void main() {
    gl_Position=light_vp*vec4(in_pos,1.);
    // The emitters themselves never darken their own cone.
    if(in_fx.x>.4) gl_Position=vec4(3.,3.,3.,1.);
}
