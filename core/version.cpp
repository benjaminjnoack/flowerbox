// Build identification, reported by the "id" remote command. The Makefile
// rebuilds this file on every build and passes GIT_REV (from
// `git describe`: the version tag, docs/releasing.md), FLOWERBOX_REV (the
// same for flowerbox), PROJECT_NAME (the Makefile's TARGET) and APP_NAME
// (where the program runs: flash, sram or qspi, from APP_TYPE).
#ifndef GIT_REV
#define GIT_REV "unknown"
#endif
#ifndef FLOWERBOX_REV
#define FLOWERBOX_REV "unknown"
#endif
#ifndef PROJECT_NAME
#define PROJECT_NAME "unknown"
#endif
#ifndef APP_NAME
#define APP_NAME "unknown"
#endif

extern const char* const kProjectName  = PROJECT_NAME;
extern const char* const kGitRev       = GIT_REV;
extern const char* const kFlowerboxRev = FLOWERBOX_REV;
extern const char* const kBuildTime    = __DATE__ " " __TIME__;
extern const char* const kAppName      = APP_NAME;
