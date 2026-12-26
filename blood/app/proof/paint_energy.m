#import <Foundation/Foundation.h>
extern NSDictionary *IOReportCopyChannelsInGroup(NSString *,NSString *,uint64_t,uint64_t,uint64_t);
extern id IOReportCreateSubscription(id,NSMutableDictionary *,NSDictionary **,uint64_t,id);
extern NSDictionary *IOReportCreateSamples(id,NSDictionary *,id);
extern NSDictionary *IOReportCreateSamplesDelta(NSDictionary *,NSDictionary *,id);
extern NSString *IOReportChannelGetChannelName(NSDictionary *);
extern NSString *IOReportChannelGetUnitLabel(NSDictionary *);
extern int64_t IOReportSimpleGetIntegerValue(NSDictionary *,int);

// Run in the proof parent only. These counters include every process on the Mac.
// IOReport is private and the channel names and units vary between machines.
static id subscription;
static NSMutableDictionary *channels;
static NSDictionary *samples;

double gpu_mj(void) {
    @autoreleasepool {
        if (!subscription) {
            channels=[IOReportCopyChannelsInGroup(@"Energy Model",nil,0,0,0) mutableCopy];
            if (!channels) return NAN;
            NSDictionary *kept=nil;
            subscription=IOReportCreateSubscription(nil,channels,&kept,0,nil);
            if (!subscription) return NAN;
        }
        NSDictionary *previous=samples;
        samples=IOReportCreateSamples(subscription,channels,nil);
        if (!previous || !samples) return NAN;
        NSDictionary *diff=IOReportCreateSamplesDelta(previous,samples,nil);
        for (NSDictionary *c in diff[@"IOReportChannels"]) {
            if (![IOReportChannelGetChannelName(c) isEqual:@"GPU Energy"]) continue;
            NSString *unit=IOReportChannelGetUnitLabel(c);
            int64_t value=IOReportSimpleGetIntegerValue(c,0);
            if ([unit isEqual:@"nJ"]) return value/1e6;
            if ([unit isEqual:@"uJ"]) return value/1e3;
            if ([unit isEqual:@"mJ"]) return value;
        }
        return NAN;
    }
}
