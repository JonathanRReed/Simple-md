#import <Security/Security.h>
static BOOL bloodSigned(NSURL *url) {
    SecStaticCodeRef code=NULL;
    SecRequirementRef requirement=NULL;
    CFStringRef rule=CFSTR("anchor apple generic and identifier \"com.jonathanrreed.simplemd-blood\" and certificate leaf[subject.OU] = \"AJ9VWBRNZN\" and certificate leaf[field.1.2.840.113635.100.6.1.13] exists");
    BOOL valid=SecStaticCodeCreateWithPath((__bridge CFURLRef)url,kSecCSDefaultFlags,&code)==errSecSuccess &&
        SecRequirementCreateWithString(rule,kSecCSDefaultFlags,&requirement)==errSecSuccess &&
        SecStaticCodeCheckValidity(code,kSecCSStrictValidate,requirement)==errSecSuccess;
    if(requirement) CFRelease(requirement);
    if(code) CFRelease(code);
    return valid;
}
