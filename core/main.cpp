// flowerbox core: hardware, audio callback and remote control for a pedal
// on the Daisy Seed3 in the Seed3 Pedal dev kit. Mono guitar in, the same
// signal on both outputs. The pedal's effect.cpp supplies the DSP, the knob
// names and any extra settings (core/effect.h).
//
// IN LEFT (J2) = in[0], OUT LEFT/RIGHT (J3/J5) = out[0]/out[1]
// (Pedal pinout sheet v1.0.0; docs/pedal-kit.md "Pin map").
//
// Controls (libDaisy daisy::pedal_devkit::Hardware, docs/libdaisy.md):
//   VR1-VR6 (pot[0]-pot[5])  effect knobs, 0..1, names in effect.cpp
//   FSW1 (fsw_1, D10)        each press switches the effect on or off
//   SW3 (sw3, toggle on D22) moving it switches the effect on (lever away
//                            from the USB-C ports) or off (towards them);
//                            decides at power-up
//   SW2 (sw2, toggle on D9)  local (away from the USB-C ports) / remote
//                            (towards them)
//   LED1                     lit while the effect is on
//   Seed3 user LED           remote-control traffic (remote_commands.cpp)
//   SW1, SW4/SW5 (tactile), FSW2 (footswitch): the effect's settings, if
//   it declares any (effect::kSettings)
//   Free for the effect: LED2 (RGB, through effect::UpdateUi), expression
//   input, MIDI.
//
// Remote control (docs/remote-control.md): text commands over USB CDC on
// the kit's USB-C port (J7) set the knobs, settings and effect on/off from
// a test script. SW2 selects the mode. In local mode the hardware controls
// everything and "set" is refused. Flipping SW2 to remote copies the
// current hardware settings into the remote values, so nothing jumps; from
// then on only "set" changes them and the hardware is ignored. Flipping
// back hands everything to the hardware, and remote-only settings return
// to their initial values.
#include "pedal_devkit.h"
#include "effect.h"
#include "pedal_state.h"
#include "remote_commands.h"

using namespace daisy;
using namespace daisy::pedal_devkit;

Hardware   hw;
PedalState pedal = {};

namespace
{
// The physical reading of setting i, from its previous reading. Runs in
// the audio callback, after UpdateAllControls().
int ReadSetting(int i, int prev)
{
    const effect::Setting& s = effect::kSettings[i];
    const int              n = NumChoices(s);
    Switch*                button = nullptr;
    switch(s.source)
    {
        case effect::Source::kRemote: return s.initial;
        case effect::Source::kSw1:
        {
            // Switch3::Read(): POS_LEFT = D7 low, POS_RIGHT = D8 low,
            // POS_CENTER = neither (libDaisy src/hid/switch3.h:12-16, 29-35)
            const int pos = hw.sw1.Read();
            const int idx = pos == Switch3::POS_LEFT    ? 0
                            : pos == Switch3::POS_RIGHT ? 2
                                                        : 1;
            return idx < n ? idx : n - 1;
        }
        case effect::Source::kSw4: button = &hw.sw4; break;
        case effect::Source::kSw5: button = &hw.sw5; break;
        case effect::Source::kFsw2: button = &hw.fsw_2; break;
    }
    // Momentary: RisingEdge() is true once per press, after debouncing
    // (libDaisy src/hid/switch.h:65; docs/pedal-kit.md "Controls in firmware")
    if(button && button->RisingEdge() && n > 0)
        return (prev + 1) % n;
    return prev;
}

// A switch's debounced state. Pressed() drops out and RisingEdge() repeats
// after a single open reading (libDaisy src/hid/switch.h:65, 74), which would
// count one press twice or act on a lever nobody moved. This changes only
// after 7 equal readings (1 ms each), in either direction.
struct Contact
{
    bool closed = false; // to GND: button down, lever away from the USB-C ports

    // Call once after each Debounce(). Returns whether `closed` changed.
    bool Update(const Switch& s)
    {
        const bool was = closed;
        if(s.RisingEdge())
            closed = true;
        else if(s.FallingEdge())
            closed = false;
        return closed != was;
    }
};
Contact fx_lever;  // SW3
Contact fx_button; // FSW1

// Whether the hardware has the effect on, from its previous state: SW3 or
// FSW1, whichever was used last. After reset it follows SW3: off, then on
// once a closed SW3 has been debounced. Runs in the audio callback, after
// UpdateAllControls().
bool ReadFx(bool prev, bool settled)
{
    const bool lever_moved = fx_lever.Update(hw.sw3);
    const bool pressed     = fx_button.Update(hw.fsw_1) && fx_button.closed;
    if(lever_moved)
        return fx_lever.closed;
    return pressed && settled ? !prev : prev;
}

void InitSettings()
{
    int n = 0;
    while(n < effect::kMaxSettings && effect::kSettings[n].name)
        n++;
    pedal.num_settings = n;
    for(int i = 0; i < n; i++)
        pedal.setting_phys[i] = pedal.setting_remote[i] = pedal.setting_eff[i]
            = effect::kSettings[i].initial;
}
} // namespace

// Defaults for the optional hooks (core/effect.h): a pedal's effect.cpp
// overrides one by defining its own.
__attribute__((weak)) bool effect::SpreadWork()
{
    return false;
}

__attribute__((weak)) void
effect::UpdateUi(Hardware& hw, const effect::Params& p, bool on)
{
    (void)hw;
    (void)p;
    (void)on;
}

namespace
{
// Reads the hardware controls, picks local or remote values, publishes
// them in pedal.*_eff and fills p. Returns whether the effect is on.
//
// Called from the audio callback, once per block (1 kHz at 48 kHz /
// 48 samples), rather than from a timer interrupt of its own:
// - libDaisy expects this rate: the pots' slew is set up for 1000 Hz
//   (libDaisy src/pedal_devkit.cpp:32, src/hid/ctrl.cpp:15) and
//   Switch::Debounce() samples at most once per ms
//   (src/hid/switch.cpp:30-36), so a timer would do the same work.
// - Each block gets one consistent set of parameters, applied by
//   SetParams() right before Process() on the same interrupt. A timer
//   would need a handoff (double buffer or sequence counter) so audio
//   never sees half-written values, and the DaisySP objects must still
//   only be touched from the callback.
// - block_count marks "controls applied": the remote "set" reply
//   (remote_commands.cpp WaitApplied()) and the settle time below rely
//   on it.
bool ReadControls(effect::Params& p)
{
    hw.UpdateAllControls();

    // Physical controls. pot[n] is VR(n+1) (libDaisy src/pedal_devkit.h:26).
    for(int i = 0; i < effect::kNumKnobs; i++)
        pedal.knob_phys[i] = hw.pot[i].Value();

    // For the first 250 callbacks (about 0.25 s at 48 kHz / 48-sample
    // blocks), stay in local mode and ignore FSW1: right after reset the
    // pots read 0 and the switches read open until the ADC and debouncing
    // settle. Entering remote mode then would copy those zeros
    // (docs/pedal-kit.md), and an FSW1 held at power-up would count as a
    // press.
    constexpr uint32_t kSettleBlocks = 250;
    const bool         settled       = pedal.block_count >= kSettleBlocks;

    // Toggles: Pressed() means the pin is pulled to ground
    // (src/hid/switch.cpp:13-16, 40-41), which is the lever away from the
    // USB-C ports (user, on SW3, 2026-12-13; docs/pedal-kit.md "Controls in
    // firmware"). SW3 pressed = effect on; SW2 pressed = local mode.
    pedal.fx_phys = ReadFx(pedal.fx_phys, settled);
    const int ns  = pedal.num_settings;
    for(int i = 0; i < ns; i++)
        pedal.setting_phys[i] = ReadSetting(i, pedal.setting_phys[i]);

    const bool remote = settled && !hw.sw2.Pressed();
    if(remote && !pedal.remote_mode)
    {
        // Entering remote mode: start from the hardware settings
        for(int i = 0; i < effect::kNumKnobs; i++)
            pedal.knob_remote[i] = pedal.knob_phys[i];
        pedal.fx_remote = pedal.fx_phys;
        for(int i = 0; i < ns; i++)
            pedal.setting_remote[i] = pedal.setting_phys[i];
    }
    pedal.remote_mode = remote;

    for(int i = 0; i < effect::kNumKnobs; i++)
    {
        p.knob[i]         = remote ? pedal.knob_remote[i] : pedal.knob_phys[i];
        pedal.knob_eff[i] = p.knob[i];
    }
    for(int i = 0; i < ns; i++)
    {
        p.setting[i]         = remote ? pedal.setting_remote[i] : pedal.setting_phys[i];
        pedal.setting_eff[i] = p.setting[i];
    }
    const bool on = remote ? pedal.fx_remote : pedal.fx_phys;
    pedal.fx_eff  = on;
    return on;
}
} // namespace

namespace
{
// Starts the Cortex-M7's cycle counter, DWT CYCCNT, which counts core
// clock cycles (RM0433 60.6.2, pp. 3214-3217: CYCCNTENA is DWT_CTRL bit 0).
// The DWT only runs with DEMCR.TRCENA set, and on the Cortex-M7 its lock
// access register must get the key before DWT_CTRL can be written (CMSIS
// in libDaisy Drivers/CMSIS_5/CMSIS/Core/Include/core_cm7.h:1154, 1653, 1702;
// neither is described in RM0433 or PM0253, see docs/errata.md E19).
void EnableCycleCounter()
{
    CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk;
    DWT->LAR    = 0xC5ACCE55;
    DWT->CYCCNT = 0;
    DWT->CTRL |= DWT_CTRL_CYCCNTENA_Msk;
}

// Callback timing (audio callback only): the window sums behind
// pedal.cyc_avg and pedal.cyc_fx_avg.
uint32_t cyc_prev_start = 0;
uint32_t cyc_sum        = 0;
uint32_t cyc_fx_sum     = 0;
uint32_t cyc_blocks     = 0;

// Publishes one callback's timing. Unsigned subtraction keeps the
// differences right across CYCCNT's wrap (every 8.9 s at 480 MHz).
void RecordTiming(uint32_t t_start, uint32_t t_end, uint32_t fx)
{
    const uint32_t total = t_end - t_start;
    if(cyc_prev_start != 0)
        pedal.cyc_period = t_start - cyc_prev_start;
    cyc_prev_start = t_start;
    pedal.cyc_last = total;
    if(pedal.cyc_reset)
    {
        pedal.cyc_max   = 0;
        pedal.late      = 0;
        pedal.cyc_reset = false;
    }
    if(total > pedal.cyc_max)
        pedal.cyc_max = total;
    cyc_sum += total;
    cyc_fx_sum += fx;
    if(++cyc_blocks == kCpuWindow)
    {
        pedal.cyc_avg    = cyc_sum / kCpuWindow;
        pedal.cyc_fx_avg = cyc_fx_sum / kCpuWindow;
        cyc_sum = cyc_fx_sum = cyc_blocks = 0;
    }
}
} // namespace

// The cycle counts cover this function only: libDaisy's conversion between
// the codec's integers and floats around it (src/hid/audio.cpp:275) and the
// interrupt entry are not counted.
void AudioCallback(AudioHandle::InputBuffer  in,
                   AudioHandle::OutputBuffer out,
                   size_t                    size)
{
    const uint32_t t_start = DWT->CYCCNT;
    effect::Params p       = {};
    const bool     on      = ReadControls(p);

    const uint32_t t_fx = DWT->CYCCNT;
    effect::SetParams(p);
    for(size_t i = 0; i < size; i++)
    {
        const float dry = in[0][i]; // guitar on IN LEFT only
        // Run the effect in bypass too, so it stays settled and switching
        // on doesn't jump.
        const float wet = effect::Process(dry);
        out[0][i] = out[1][i] = on ? wet : dry;
    }

    pedal.block_count = pedal.block_count + 1;
    const uint32_t t_end = DWT->CYCCNT;
    RecordTiming(t_start, t_end, t_end - t_fx);
}

// The same work spread over the block (effect::SpreadWork()). The audio
// callback only swaps samples with the codec and reads the controls; TIM5
// then calls Slice() 48 times, a little faster than the sample rate, for
// one sample each. The output is one block later than AudioCallback()'s.
namespace
{
constexpr size_t kBlock = 48;
// Timer steps per sample: 1% less than a sample's 10,000 cycles, so the last
// slice has time to finish before the next block. The gap left at the end of
// the block is what remains of the 1 kHz rhythm.
constexpr uint32_t kSliceCycles = 9900;

TimerHandle     slice_timer;
effect::Params  sp_params = {};
bool            sp_on     = false;
float           sp_in[kBlock];
float           sp_out[kBlock];
volatile size_t sp_pos      = kBlock; // next sample to work on
uint32_t        sp_cycles   = 0;      // this block's slices
uint32_t        sp_callback = 0;      // this block's callback

// TIM5's interrupt has the lowest priority (libDaisy src/per/tim.cpp:293),
// so the audio callback and USB interrupt it.
void Slice(void*)
{
    const size_t i = sp_pos;
    if(i >= kBlock)
        return;
    const uint32_t t0 = DWT->CYCCNT;
    if(i == 0)
        effect::SetParams(sp_params);
    const float dry = sp_in[i];
    const float wet = effect::Process(dry); // in bypass too, as above
    sp_out[i]       = sp_on ? wet : dry;
    sp_cycles += DWT->CYCCNT - t0;
    sp_pos = i + 1;
}

void SpreadCallback(AudioHandle::InputBuffer  in,
                    AudioHandle::OutputBuffer out,
                    size_t                    size)
{
    const uint32_t t_start = DWT->CYCCNT;
    for(size_t i = 0; i < size; i++)
        out[0][i] = out[1][i] = sp_out[i];
    if(sp_pos < kBlock)
    {
        // Too slow: Slice() may be halfway through a sample, so leave its
        // data alone. It goes on with the old block and this one is lost.
        pedal.late = pedal.late + 1;
        return;
    }
    // The block just finished: its callback and its slices
    RecordTiming(t_start, t_start + sp_callback + sp_cycles, sp_cycles);
    for(size_t i = 0; i < size; i++)
        sp_in[i] = in[0][i]; // guitar on IN LEFT only
    sp_on             = ReadControls(sp_params);
    pedal.block_count = pedal.block_count + 1;
    sp_cycles         = 0;
    sp_pos            = 0;
    // First slice as soon as this interrupt is over, the rest from there
    TIM5->CNT   = TIM5->ARR - 1;
    sp_callback = DWT->CYCCNT - t_start;
}

void StartSpread()
{
    TimerHandle::Config cfg;
    cfg.periph     = TimerHandle::Config::Peripheral::TIM_5;
    cfg.enable_irq = true;
    // The timer clock is twice PCLK1 (libDaisy src/per/tim.cpp, GetFreq)
    cfg.period = static_cast<uint32_t>(static_cast<uint64_t>(kSliceCycles)
                                       * System::GetPClk1Freq() * 2
                                       / System::GetSysClkFreq())
                 - 1;
    slice_timer.Init(cfg);
    slice_timer.SetCallback(Slice);
    slice_timer.Start();
}
} // namespace

int main(void)
{
    hw.Init(); // Seed3 at 480 MHz, audio 48 kHz, 48-sample blocks
    InitSettings();
    effect::Init(hw.seed.AudioSampleRate());
    EnableCycleCounter();

    pedal.spread = effect::SpreadWork();
    if(pedal.spread)
    {
        StartSpread();
        hw.seed.StartAudio(SpreadCallback);
    }
    else
        hw.seed.StartAudio(AudioCallback);
    remote_commands::Init();

    while(true)
    {
        remote_commands::Service(hw.seed);

        const bool on = pedal.fx_eff;
        hw.led1.Set(on);
        hw.led1.Update();

        effect::Params p = {};
        for(int i = 0; i < effect::kNumKnobs; i++)
            p.knob[i] = pedal.knob_eff[i];
        for(int i = 0; i < pedal.num_settings; i++)
            p.setting[i] = pedal.setting_eff[i];
        effect::UpdateUi(hw, p, on);

        System::Delay(1);
    }
}
