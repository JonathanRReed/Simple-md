#pragma once
struct Ink {
    u32 kind, rgba;
    float x,y,w,h,a,b,line,dash;
    u32 start,count;
};
extern "C" u32 sm_chart(const Ink *,size_t,const u8 *,size_t,u32,u32,float,u8 *,size_t);
