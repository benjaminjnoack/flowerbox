// Build identification, reported by the "id" remote command. The Makefile
// rebuilds this file on every build and passes GIT_REV (from
// `git describe --always --dirty`) and PROJECT_NAME (the Makefile's TARGET).
#ifndef GIT_REV
#define GIT_REV "unknown"
#endif
#ifndef PROJECT_NAME
#define PROJECT_NAME "unknown"
#endif

extern const char* const kProjectName = PROJECT_NAME;
extern const char* const kGitRev      = GIT_REV;
extern const char* const kBuildTime   = __DATE__ " " __TIME__;
