#version 330
in vec2 uv;
uniform sampler2D frame;
uniform vec2 resolution;
uniform float grain,dither,levels,vignette,alarm,ghost,static_fx,scan,clock,fade,bloom;
uniform vec3 grade;
out vec4 out_color;
float rand(vec2 v) { return fract(sin(dot(v,vec2(12.9898,78.233)))*43758.5453); }
const float bayer[16]=float[16](0.,8.,2.,10.,12.,4.,14.,6.,3.,11.,1.,9.,15.,7.,13.,5.);
void main(){
    vec2 px=1./resolution, p=uv;
    float epoch=floor(clock*15.);
    float line=rand(vec2(epoch,floor(p.y*35.)));
    p.x+=static_fx*step(.91,line)*(line-.95)*1.3;
    p.x+=ghost*.009*sin(18.*p.y+clock*3.);
    vec3 col=texture(frame,p).rgb;
    if(ghost>0.) {
        col.r=mix(col.r,texture(frame,p+vec2(.022*ghost,.005)).r,ghost);
        col.b=mix(col.b,texture(frame,p-vec2(.018*ghost,.005)).b,ghost);
    }
    // A small bloom from very bright lamps only; retain the hard silhouette.
    if (bloom>0.) {
        vec3 a=vec3(0.);
        for(int i=1;i<=3;i++) {
            vec2 s=px*float(i*i);
            a+=max(vec3(0.),texture(frame,p+s*vec2(1.,0.)).rgb-.68);
            a+=max(vec3(0.),texture(frame,p-s*vec2(1.,0.)).rgb-.68);
            a+=max(vec3(0.),texture(frame,p+s*vec2(0.,1.)).rgb-.68);
            a+=max(vec3(0.),texture(frame,p-s*vec2(0.,1.)).rgb-.68);
        }
        col+=a*(bloom/12.);
    }
    float luma=dot(col,vec3(.299,.587,.114));
    col=mix(vec3(luma),col,.94)*grade;
    col*=1.-vignette*smoothstep(.05,.58,dot(uv-.5,uv-.5));
    col+=vec3(.15,.014,.006)*alarm*(.6+.4*sin(clock*11.));
    col+=vec3(.006,.009,.012);
    col+=(rand(gl_FragCoord.xy+epoch)-.5)*(grain+static_fx*.24);
    col*=1.-scan*.23*mod(floor(gl_FragCoord.y),2.);
    ivec2 c=ivec2(gl_FragCoord.xy)%4;
    float offset=(bayer[c.x+4*c.y]-7.5)/16.;
    if (levels>0.) col=floor(col*levels+.5+offset*dither)/levels;
    out_color=vec4(clamp(col*fade,0.,1.),1.);
}
