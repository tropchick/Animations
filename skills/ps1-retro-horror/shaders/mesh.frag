#version 330
uniform sampler2DArray plates;
uniform sampler2D shadow_map, mirror_map;
uniform float warp, fog, wetness, clock, flash, exposure;
uniform vec3 eye, fog_color, torch_pos, torch_dir, key_pos, key;
uniform vec2 resolution;
uniform bool reflection, mirror_enabled;
in vec3 world, normal, tint, fx, bounce, direct;
in vec2 uv;
noperspective in vec2 affine_uv;
flat in int layer;
in vec4 shadow_uv;
out vec4 out_color;

float shade() {
    vec3 q=shadow_uv.xyz/shadow_uv.w*.5+.5;
    if(any(lessThan(q,vec3(0.))) || any(greaterThan(q,vec3(1.))) || shadow_uv.w<=0.) return 1.;
    vec2 d=1./vec2(textureSize(shadow_map,0));
    float a=0.;
    for(int y=0;y<2;y++)for(int x=0;x<2;x++) {
        float depth=texture(shadow_map,q.xy+(vec2(x,y)-.5)*d).r;
        a+=step(q.z-.0005,depth);
    }
    return .17+.2075*a;
}

void main() {
    if(reflection && (world.y<.001 || fx.y>.6)) discard;
    vec2 st=mix(uv,affine_uv,warp);
    vec3 base=texture(plates,vec3(st,layer)).rgb*tint;
    vec3 N=normalize(normal), V=normalize(eye-world);
    float dist=length(eye-world);
    float alpha=fx.z;
    vec3 col;
    if(fx.x< -1.5) {
        float d=length((uv-.5)*2.);
        alpha*=1.-smoothstep(.07,1.,d);
        col=base;
    } else if (fx.x<-.5) {
        float d=length((uv-.5)*2.);
        alpha*=pow(max(0.,1.-d),2.);
        col=base;
    } else {
        vec3 from=world-torch_pos;
        float cone=dot(normalize(from),normalize(torch_dir));
        float strength=flash*(smoothstep(.929,.975,cone)+.58*smoothstep(.979,.999,cone));
        vec3 lamp=vec3(1.,.94,.76)*strength*max(.15,dot(N,-normalize(from)))/(1.+.117*dot(from,from));
        col=base*(bounce+direct*shade()+lamp);
        float spec=pow(max(0.,dot(reflect(normalize(world-key_pos),N),V)),25.);
        col+=key*spec*fx.y*.63;
        if(fx.x>0.) col=mix(col,base*fx.x,min(1.,fx.x));
        if(fx.y>.6 && mirror_enabled && !reflection) {
            vec2 uvScreen=gl_FragCoord.xy/resolution;
            vec3 g=texture(plates,vec3(world.xz*.19,33.)).rgb;
            float grain=g.r;
            float pool=smoothstep(.30,.64,grain);
            vec2 offset=(vec2(grain,texture(plates,vec3(world.zx*.41,33.)).r)-.5)*vec2(.019,.046);
            vec3 mirror=texture(mirror_map,clamp(uvScreen+offset,vec2(.001),vec2(.999))).rgb;
            float wet=wetness*fx.y*(.15+.73*pool)*(.63+.37*(1.-abs(V.y)));
            col=mix(col,mirror,clamp(wet,0.,.9));
            col+=pow(max(vec3(0.),mirror-.56),vec3(2.))*wetness*(.35+pool);
        }
    }
    float haze=exp(-pow(max(0.,dist-.3)*fog,1.35));
    col=mix(fog_color,col*exposure,haze);
    out_color=vec4(clamp(col,0.,1.4),alpha);
}
