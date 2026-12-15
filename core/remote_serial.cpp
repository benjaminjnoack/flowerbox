#include "remote_serial.h"
#include "daisy_seed.h"
#include <string.h>

using namespace daisy;

namespace remote
{
namespace
{
UsbHandle usb;

// Receive ring buffer, filled from the USB interrupt (libDaisy calls the
// callback from CDC_Receive_HS after re-arming the endpoint with the same
// buffer, src/usbd/usbd_cdc_if.c:415-422, so the bytes are copied out
// at once).
constexpr size_t  kRxSize = 512; // power of two
uint8_t           rx_buf[kRxSize];
volatile uint32_t rx_head = 0; // written by the interrupt
volatile uint32_t rx_tail = 0; // written by Poll()

void OnReceive(uint8_t* buf, uint32_t* len)
{
    for(uint32_t i = 0; i < *len; i++)
    {
        const uint32_t next = (rx_head + 1) & (kRxSize - 1);
        if(next == rx_tail)
            return; // full: drop the rest
        rx_buf[rx_head] = buf[i];
        rx_head         = next;
    }
}

constexpr size_t kLineSize = 128;
char             line[kLineSize];
size_t           line_len  = 0;
bool             overflow  = false;

// Two transmit buffers. CDC_Transmit_HS hands the buffer to the driver and
// returns USBD_BUSY while a previous transfer is in progress
// (src/usbd/usbd_cdc_if.c:433-447), so the buffer last accepted may still
// be in use; always fill the other one.
constexpr size_t kTxSize = 256;
uint8_t          tx_buf[2][kTxSize];
int              tx_last = 1; // index of the buffer last accepted

constexpr uint32_t kTxTimeoutMs = 5;
} // namespace

void Init()
{
    usb.Init(UsbHandle::FS_EXTERNAL);
    usb.SetReceiveCallback(OnReceive, UsbHandle::FS_EXTERNAL);
}

const char* Poll()
{
    while(rx_tail != rx_head)
    {
        const char c = static_cast<char>(rx_buf[rx_tail]);
        rx_tail      = (rx_tail + 1) & (kRxSize - 1);
        if(c == '\r' || c == '\n')
        {
            if(line_len == 0 && !overflow)
                continue; // blank line, or the second half of "\r\n"
            line[line_len] = '\0';
            const bool was_overflow = overflow;
            line_len                = 0;
            overflow                = false;
            if(was_overflow)
            {
                SendLine("err line too long");
                continue;
            }
            return line;
        }
        if(line_len < kLineSize - 1)
            line[line_len++] = c;
        else
            overflow = true;
    }
    return nullptr;
}

bool SendLine(const char* text)
{
    const int next = 1 - tx_last;
    size_t    n    = strlen(text);
    if(n > kTxSize - 2)
        n = kTxSize - 2;
    memcpy(tx_buf[next], text, n);
    tx_buf[next][n++] = '\r';
    tx_buf[next][n++] = '\n';

    const uint32_t start = System::GetNow();
    while(usb.TransmitExternal(tx_buf[next], n) != UsbHandle::Result::OK)
    {
        if(System::GetNow() - start >= kTxTimeoutMs)
            return false;
    }
    tx_last = next;
    return true;
}
} // namespace remote
