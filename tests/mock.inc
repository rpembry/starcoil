// SPDX-License-Identifier: GPL-2.0-or-later
enum { MOD_MASK_SHIFT=0x22 };
static bool caps_test;
static unsigned report_count,nchar;
static uint8_t reports[4];
static char captured[128];
typedef struct { bool caps_lock; } led_test_t;
static led_test_t host_keyboard_led_state(void){return (led_test_t){caps_test};}
static void clear_mods(void){mods=0;}
static void clear_weak_mods(void){weak=0;}
static void clear_oneshot_mods(void){oneshot=0;}
static void set_mods(uint8_t m){mods=m;}
static void set_weak_mods(uint8_t m){weak=m;}
static void set_oneshot_mods(uint8_t m){oneshot=m;}
static void send_keyboard_report(void){assert(report_count<4); reports[report_count++]=mods|weak|oneshot;}
static void send_string_with_delay(const char *s,uint8_t delay){
    assert(delay==5 && !mods && !weak && !oneshot);
    while(*s){
        char c=*s++;
        if (caps_test && c>='A' && c<='Z')c+='a'-'A';
        else if(caps_test && c>='a' && c<='z')c-='a'-'A';
        assert(nchar+1<sizeof captured);
        captured[nchar++]=c;
        captured[nchar]=0;
    }
}
