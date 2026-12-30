// Remote-control commands (one per line, words separated by spaces):
//
//   id                     project name, version (git describe), build
//                          time, where it runs (app=flash|sram|qspi) and
//                          flowerbox's version (flowerbox=)
//   mode                   "mode remote" or "mode local" (SW2)
//   get                    one "state" line: mode, values in effect and
//                          the physical controls
//   set <knob> <0..1>      knob names from effect.cpp (vr1..vr6 in the
//                          template)
//   set fx on|off          effect on / bypass (SW3 and FSW1)
//   set <setting> <value>  the effect's settings (effect::kSettings), one
//                          of the setting's value names
//                          ("set" needs SW2 in the remote position)
//   stream <hz>            send "state" lines at up to 100 Hz; 0 stops
//   cpu                    one "cpu" line: audio callback time in cycles
//   cpu reset              restart the "max" of "cpu"
//   bootloader             reset into the Daisy Bootloader and stay there
//                          for DFU (only if it started this program)
//   help
//
// Replies start with "ok", "err", "state", "mode", "id", "cpu" or "help". "set"
// replies only after the audio callback has run with the new value. This is
// the convention in docs/remote-control.md; tools/bench/pedal_remote.py and
// scope.py depend on it. A pedal adds settings (a 3-position switch, a
// test switch such as "match") in its effect.cpp, not here
// (core/effect.h, effect::kSettings).
#include "remote_commands.h"
#include "effect.h"
#include "pedal_state.h"
#include "remote_serial.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>

using namespace daisy;

extern const char* const kProjectName;
extern const char* const kGitRev;
extern const char* const kFlowerboxRev;
extern const char* const kBuildTime;
extern const char* const kAppName;

namespace remote_commands
{
namespace
{
constexpr uint32_t kTrafficLedMs = 50; // minimum on-time of the traffic LED
uint32_t           led_off_ms    = 0;
bool               led_lit       = false;

uint32_t stream_period_ms = 0; // 0 = off
uint32_t stream_next_ms   = 0;

// True once time a is at or after time b, across wrap-around.
bool Reached(uint32_t now, uint32_t t)
{
    return now - t < 0x80000000u;
}

// Formats a value with three decimals; newlib-nano's printf has no %f.
void Fmt3(char* dst, size_t n, float v)
{
    const int   neg = v < 0.0f;
    const float a   = neg ? -v : v;
    int         m   = static_cast<int>(a * 1000.0f + 0.5f);
    snprintf(dst, n, "%s%d.%03d", neg ? "-" : "", m / 1000, m % 1000);
}

// Builds a reply line from strings; text that doesn't fit is cut off.
// (Strings only: vsnprintf would add about 0.5 KB of flash.)
struct Line
{
    char   buf[384];
    size_t n = 0;
    Line() { buf[0] = '\0'; }
    __attribute__((noinline)) Line& operator<<(const char* s)
    {
        while(*s && n < sizeof buf - 1)
            buf[n++] = *s++;
        buf[n] = '\0';
        return *this;
    }
};

const char* ChoiceName(int setting, int value)
{
    const effect::Setting& s = effect::kSettings[setting];
    return value >= 0 && value < NumChoices(s) ? s.choices[value] : "?";
}

void SendState()
{
    Line l;
    char v[16];
    snprintf(v, sizeof v, "%lu", static_cast<unsigned long>(System::GetNow()));
    l << "state t=" << v << " mode=" << (pedal.remote_mode ? "remote" : "local")
      << " fx=" << (pedal.fx_eff ? "on" : "off");
    for(int i = 0; i < pedal.num_settings; i++)
        l << " " << effect::kSettings[i].name << "="
          << ChoiceName(i, pedal.setting_eff[i]);
    for(int i = 0; i < effect::kNumKnobs; i++)
    {
        Fmt3(v, sizeof v, pedal.knob_eff[i]);
        l << " " << effect::kKnobNames[i] << "=" << v;
    }
    l << " | phys fx=" << (pedal.fx_phys ? "on" : "off");
    for(int i = 0; i < pedal.num_settings; i++)
        if(effect::kSettings[i].source != effect::Source::kRemote)
            l << " " << effect::kSettings[i].name << "="
              << ChoiceName(i, pedal.setting_phys[i]);
    l << " knobs=";
    for(int i = 0; i < effect::kNumKnobs; i++)
    {
        Fmt3(v, sizeof v, pedal.knob_phys[i]);
        l << (i ? "," : "") << v;
    }
    remote::SendLine(l.buf);
}

// "cpu": the audio callback's cost in CPU cycles (main.cpp, DWT CYCCNT)
// and as a share of the time between callbacks.
void SendCpu()
{
    const uint32_t last = pedal.cyc_last, avg = pedal.cyc_avg,
                   max = pedal.cyc_max, fx = pedal.cyc_fx_avg,
                   period = pedal.cyc_period;
    // Before the second callback there is no period yet: use the nominal
    // block, 48 samples x 10,000 cycles (480 MHz / 48 kHz).
    const uint32_t budget = period ? period : 480000;
    char           buf[180], load[16], peak[16];
    Fmt3(load, sizeof load, 100.0f * avg / budget);
    Fmt3(peak, sizeof peak, 100.0f * max / budget);
    snprintf(buf, sizeof buf,
             "cpu block=%lu avg=%lu max=%lu fx=%lu period=%lu load=%s%% "
             "peak=%s%%",
             static_cast<unsigned long>(last), static_cast<unsigned long>(avg),
             static_cast<unsigned long>(max), static_cast<unsigned long>(fx),
             static_cast<unsigned long>(period), load, peak);
    if(pedal.spread)
    {
        const size_t n = strlen(buf);
        snprintf(buf + n, sizeof buf - n, " late=%lu",
                 static_cast<unsigned long>(pedal.late));
    }
    remote::SendLine(buf);
}

// Waits until the audio callback has started and finished a run after the
// change, so a following measurement sees the new value.
void WaitApplied()
{
    const uint32_t start = pedal.block_count;
    const uint32_t t0    = System::GetNow();
    while(pedal.block_count - start < 2 && System::GetNow() - t0 < 50) {}
}

// Parses a plain decimal such as "0.73", "1" or ".5" (no sign, no
// exponent). strtof would add about 6 KB of flash for the same job.
bool ParseUnit(const char* s, float* out)
{
    float v = 0.0f, scale = 1.0f;
    bool  digits = false, point = false;
    for(; *s; s++)
    {
        if(*s >= '0' && *s <= '9')
        {
            digits = true;
            if(point)
            {
                scale *= 0.1f;
                v += (*s - '0') * scale;
            }
            else
                v = v * 10.0f + (*s - '0');
        }
        else if(*s == '.' && !point)
            point = true;
        else
            return false;
    }
    *out = v;
    return digits;
}

int FindKnob(const char* name)
{
    for(int i = 0; i < effect::kNumKnobs; i++)
        if(strcmp(name, effect::kKnobNames[i]) == 0)
            return i;
    return -1;
}

int FindSetting(const char* name)
{
    for(int i = 0; i < pedal.num_settings; i++)
        if(strcmp(name, effect::kSettings[i].name) == 0)
            return i;
    return -1;
}

void HandleSet(const char* name, const char* arg)
{
    char reply[64];
    if(!name || !arg)
    {
        remote::SendLine("err usage: set <name> <value>");
        return;
    }
    if(!pedal.remote_mode)
    {
        remote::SendLine("err local mode: flip SW2 to remote");
        return;
    }
    const int knob = FindKnob(name);
    if(knob >= 0)
    {
        float v;
        if(!ParseUnit(arg, &v) || v > 1.0f)
        {
            remote::SendLine("err knob value must be 0..1");
            return;
        }
        pedal.knob_remote[knob] = v;
        WaitApplied();
        char vs[16];
        Fmt3(vs, sizeof vs, v);
        snprintf(reply, sizeof reply, "ok %s=%s", name, vs);
        remote::SendLine(reply);
        return;
    }
    if(strcmp(name, "fx") == 0)
    {
        bool v;
        if(strcmp(arg, "on") == 0 || strcmp(arg, "1") == 0)
            v = true;
        else if(strcmp(arg, "off") == 0 || strcmp(arg, "0") == 0)
            v = false;
        else
        {
            remote::SendLine("err fx takes on|off");
            return;
        }
        pedal.fx_remote = v;
        WaitApplied();
        remote::SendLine(v ? "ok fx=on" : "ok fx=off");
        return;
    }
    const int setting = FindSetting(name);
    if(setting >= 0)
    {
        const effect::Setting& s = effect::kSettings[setting];
        const int              n = NumChoices(s);
        for(int c = 0; c < n; c++)
            if(strcmp(arg, s.choices[c]) == 0)
            {
                pedal.setting_remote[setting] = c;
                WaitApplied();
                snprintf(reply, sizeof reply, "ok %s=%s", s.name, s.choices[c]);
                remote::SendLine(reply);
                return;
            }
        Line l;
        l << "err " << s.name << " takes ";
        for(int c = 0; c < n; c++)
            l << (c ? "|" : "") << s.choices[c];
        remote::SendLine(l.buf);
        return;
    }
    remote::SendLine("err unknown name (try help)");
}

// "bootloader": resets into the Daisy Bootloader with no timeout, so the
// next DFU flash needs no button. libDaisy only allows it from a program the
// bootloader started (src/sys/system.cpp:317-323), which BOOT_APP marks at
// build time (core/Makefile:234, 241).
void EnterBootloader()
{
#ifdef BOOT_APP
    remote::SendLine("ok bootloader");
    System::Delay(50); // let the reply reach the host before USB drops
    System::ResetToBootloader(System::DAISY_INFINITE_TIMEOUT);
#else
    remote::SendLine("err bootloader: this build runs from internal flash "
                     "(use BOOT+RESET)");
#endif
}

void SendHelp()
{
    Line l;
    l << "help id | get | set <";
    for(int i = 0; i < effect::kNumKnobs; i++)
        l << (i ? "|" : "") << effect::kKnobNames[i];
    l << "> <0..1>";
    remote::SendLine(l.buf);
    remote::SendLine("help set fx on|off | mode | stream <0..100 Hz> | cpu [reset]");
    remote::SendLine("help bootloader");
    for(int i = 0; i < pedal.num_settings; i++)
    {
        const effect::Setting& s = effect::kSettings[i];
        Line                   h;
        h << "help set " << s.name << " ";
        for(int c = 0; c < NumChoices(s); c++)
            h << (c ? "|" : "") << s.choices[c];
        remote::SendLine(h.buf);
    }
    remote::SendLine("help (set needs SW2 on remote: lever towards the USB-C ports)");
}

// Splits off the next space-separated word in place (newlib's strtok
// would pull in its reentrancy and assert support).
char* NextWord(char** p)
{
    char* s = *p;
    while(*s == ' ' || *s == '\t')
        s++;
    if(!*s)
        return nullptr;
    char* w = s;
    while(*s && *s != ' ' && *s != '\t')
        s++;
    if(*s)
        *s++ = '\0';
    *p = s;
    return w;
}

void HandleCommand(char* line)
{
    char* p    = line;
    char* cmd  = NextWord(&p);
    char* arg1 = NextWord(&p);
    char* arg2 = NextWord(&p);
    if(!cmd)
        return;
    if(strcmp(cmd, "get") == 0)
        SendState();
    else if(strcmp(cmd, "set") == 0)
        HandleSet(arg1, arg2);
    else if(strcmp(cmd, "mode") == 0)
        remote::SendLine(pedal.remote_mode ? "mode remote" : "mode local");
    else if(strcmp(cmd, "stream") == 0)
    {
        const int hz = arg1 ? atoi(arg1) : -1;
        if(hz < 0 || hz > 100)
        {
            remote::SendLine("err stream takes 0..100 (Hz)");
            return;
        }
        stream_period_ms = hz ? 1000 / hz : 0;
        stream_next_ms   = System::GetNow();
        char reply[32];
        snprintf(reply, sizeof reply, "ok stream %d", hz);
        remote::SendLine(reply);
    }
    else if(strcmp(cmd, "cpu") == 0)
    {
        if(!arg1)
            SendCpu();
        else if(strcmp(arg1, "reset") == 0)
        {
            pedal.cyc_reset = true;
            WaitApplied();
            remote::SendLine("ok cpu reset");
        }
        else
            remote::SendLine("err cpu takes no argument or reset");
    }
    else if(strcmp(cmd, "id") == 0)
    {
        Line l;
        l << "id " << kProjectName << " " << kGitRev << " built " << kBuildTime
          << " app=" << kAppName << " flowerbox=" << kFlowerboxRev;
        remote::SendLine(l.buf);
    }
    else if(strcmp(cmd, "bootloader") == 0)
        EnterBootloader();
    else if(strcmp(cmd, "help") == 0)
        SendHelp();
    else
        remote::SendLine("err unknown command (try help)");
}
} // namespace

void Init()
{
    remote::Init();
}

void Service(DaisySeed& seed)
{
    // Not libDaisy's USB logger: it blocks once a host has read the port
    // and then closes it (src/hid/logger.cpp:74-78; docs/libdaisy.md).
    // Seed3 user LED (PC7, lit when high: Seed3 datasheet p. 37; libDaisy
    // src/daisy_seed.cpp:5-6) shows command traffic: on when a command
    // arrives, off once its reply is sent, but lit for at least
    // kTrafficLedMs so a quick exchange is still visible.
    if(char* line = const_cast<char*>(remote::Poll()))
    {
        const uint32_t t_in = System::GetNow();
        seed.SetLed(true);
        HandleCommand(line);
        const uint32_t t_out = System::GetNow();
        led_off_ms = Reached(t_out, t_in + kTrafficLedMs) ? t_out : t_in + kTrafficLedMs;
        led_lit    = true;
    }
    if(led_lit && Reached(System::GetNow(), led_off_ms))
    {
        seed.SetLed(false);
        led_lit = false;
    }
    if(stream_period_ms && Reached(System::GetNow(), stream_next_ms))
    {
        stream_next_ms += stream_period_ms;
        if(Reached(System::GetNow(), stream_next_ms))
            stream_next_ms = System::GetNow() + stream_period_ms; // behind: skip
        SendState();
    }
}
} // namespace remote_commands
