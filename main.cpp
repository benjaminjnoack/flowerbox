// flowerbox: starter firmware for the Daisy Seed3 in the Seed3 Pedal dev
// kit. Mono guitar in, the same signal on both outputs, an effect hook
// (effect.h; a passthrough here) and remote control over the kit's USB-C.
//
// IN LEFT (J2) = in[0], OUT LEFT/RIGHT (J3/J5) = out[0]/out[1]
// (Pedal pinout sheet v1.0.0; docs/pedal-kit.md "Pin map").
//
// Controls (libDaisy daisy::pedal_devkit::Hardware, docs/libdaisy.md):
//   VR1-VR6 (pot[0]-pot[5])  effect knobs, 0..1, names in effect.cpp
//   SW3 (sw3, toggle on D22) effect on (lever away from the USB-C ports)
//                            / bypass
//   SW2 (sw2, toggle on D9)  local (away from the USB-C ports) / remote
//                            (towards them)
//   LED1                     lit while the effect is on
//   Seed3 user LED           remote-control traffic (remote_commands.cpp)
//   Free for the project: SW1 (3-position), SW4/SW5 (tactile), FSW1/FSW2
//   (footswitches), LED2 (RGB), expression input, MIDI.
//
// Remote control (docs/remote-control.md): text commands over USB CDC on
// the kit's USB-C port (J7) set the knobs and SW3 from a test script. SW2
// selects the mode. In local mode the hardware controls everything and
// "set" is refused. Flipping SW2 to remote copies the current hardware
// settings into the remote values, so nothing jumps; from then on only
// "set" changes them and the knobs and SW3 are ignored.
#include "pedal_devkit.h"
#include "effect.h"
#include "pedal_state.h"
#include "remote_commands.h"

using namespace daisy;
using namespace daisy::pedal_devkit;

Hardware   hw;
PedalState pedal = {};

void AudioCallback(AudioHandle::InputBuffer  in,
                   AudioHandle::OutputBuffer out,
                   size_t                    size)
{
    hw.UpdateAllControls();

    // Physical controls. pot[n] is VR(n+1) (libDaisy src/pedal_devkit.h:26).
    for(int i = 0; i < effect::kNumKnobs; i++)
        pedal.knob_phys[i] = hw.pot[i].Value();
    // Toggles: Pressed() means the pin is pulled to ground
    // (src/hid/switch.cpp:13-16, 40-41), which is the lever away from the
    // USB-C ports (user, on SW3, 2026-12-13; docs/pedal-kit.md "Controls in
    // firmware"). SW3 pressed = effect on; SW2 pressed = local mode.
    pedal.fx_phys = hw.sw3.Pressed();

    // Stay in local mode for the first 250 callbacks (about 0.25 s at
    // 48 kHz / 48-sample blocks): right after reset the pots read 0 and the
    // switches read open until the ADC and debouncing settle, and entering
    // remote mode then would copy those zeros (docs/pedal-kit.md).
    constexpr uint32_t kSettleBlocks = 250;
    const bool remote = pedal.block_count >= kSettleBlocks && !hw.sw2.Pressed();
    if(remote && !pedal.remote_mode)
    {
        // Entering remote mode: start from the hardware settings
        for(int i = 0; i < effect::kNumKnobs; i++)
            pedal.knob_remote[i] = pedal.knob_phys[i];
        pedal.fx_remote = pedal.fx_phys;
    }
    pedal.remote_mode = remote;

    effect::Params p;
    for(int i = 0; i < effect::kNumKnobs; i++)
    {
        p.knob[i]          = remote ? pedal.knob_remote[i] : pedal.knob_phys[i];
        pedal.knob_eff[i] = p.knob[i];
    }
    const bool on = remote ? pedal.fx_remote : pedal.fx_phys;
    pedal.fx_eff  = on;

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
}

int main(void)
{
    hw.Init(); // Seed3 at 480 MHz, audio 48 kHz, 48-sample blocks
    effect::Init(hw.seed.AudioSampleRate());

    hw.seed.StartAudio(AudioCallback);
    remote_commands::Init();

    while(true)
    {
        remote_commands::Service(hw.seed);

        hw.led1.Set(pedal.fx_eff);
        hw.led1.Update();
        System::Delay(1);
    }
}
