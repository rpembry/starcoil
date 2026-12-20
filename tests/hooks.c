// SPDX-License-Identifier: GPL-2.0-or-later
// Native harness for the compiled keymap hooks. No hardware, VIA data, or HID.
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

enum { MATRIX_ROWS=6, MATRIX_COLS=20, RGB_MATRIX_LED_COUNT=108, NO_LED=255, MAC_FN=1, WIN_FN=3 };
enum { TRANSPORT_USB=1, TRANSPORT_P2P4=4, TRANSPORT_BLUETOOTH=2, TRANSPORT_WIRELESS=6 };
enum { USB_ACTIVE=1, USB_SUSPENDED=2, KC_4=33 };
#define S(x) (0x200|(x))
#define G(x) (0x800|(x))
typedef uint32_t matrix_row_t;
typedef struct { struct { struct { uint8_t row,col; } key; bool pressed; } event; } keyrecord_t;
static struct { uint8_t matrix_co[MATRIX_ROWS][MATRIX_COLS]; struct { uint8_t x,y; } point[RGB_MATRIX_LED_COUNT]; } g_led_config;
static struct { uint8_t state; } USB_DRIVER={USB_ACTIVE};
static uint8_t mode=TRANSPORT_USB, brightness=92, mods, weak, oneshot, oneshot_locked, fn;
static bool battery_low, empty, enabled=true, cable=true;
static uint32_t now, transport_changes, mac_shots, actions, common, sleep_resets;
static uint8_t pwm[RGB_MATRIX_LED_COUNT][3];
matrix_row_t raw_matrix[MATRIX_ROWS], mat[MATRIX_ROWS];
static bool matrix_is_on(uint8_t r,uint8_t c){ return !!(mat[r]&(1u<<c)); }
static matrix_row_t matrix_get_row(uint8_t row){return mat[row];}
static bool is_keyboard_master(void){return true;}
static bool layer_state_is(uint8_t m){return fn==m;}
static uint8_t get_mods(void){return mods;}
static uint8_t get_weak_mods(void){return weak;}
static uint8_t get_oneshot_mods(void){return oneshot;}
static uint8_t get_oneshot_locked_mods(void){return oneshot_locked;}
static uint32_t timer_read32(void){return now;}
static uint32_t timer_elapsed32(uint32_t since){return now-since;}
static uint8_t get_transport(void){return mode;}
static void set_transport(uint8_t t){mode=t; ++transport_changes;}
static bool usb_power_connected(void){return cable;}
static bool battery_is_critical_low(void){return battery_low;}
static bool battery_is_empty(void){return empty;}
static void lpm_timer_reset(void){++sleep_resets;}
static void rgb_matrix_disable_time_reset(void){}
static uint8_t rgb_matrix_get_val(void){return brightness;}
static uint8_t rgb_matrix_get_hue(void){return 39;}
static uint8_t rgb_matrix_get_sat(void){return 116;}
static void rgb_matrix_sethsv_noeeprom(uint8_t h,uint8_t s,uint8_t v){assert(h==39 && s==116); brightness=v;}
static bool rgb_matrix_is_enabled(void){return enabled;}
static void rgb_matrix_enable_noeeprom(void){enabled=true; while(brightness<48)brightness+=17;}
static void rgb_matrix_disable_noeeprom(void){enabled=false;}
static void rgb_matrix_set_color(int i,uint8_t r,uint8_t g,uint8_t b){
    assert(i>=0 && i<RGB_MATRIX_LED_COUNT); pwm[i][0]=r; pwm[i][1]=g; pwm[i][2]=b;
}
static void rgb_matrix_set_color_all(uint8_t r,uint8_t g,uint8_t b){for(int i=0;i<108;++i)rgb_matrix_set_color(i,r,g,b);}
enum { RGB_MATRIX_SOLID_COLOR=1 };
static uint8_t rgb_mode=11;
static uint8_t rgb_matrix_get_mode(void){return rgb_mode;}
static void rgb_matrix_mode_noeeprom(uint8_t m){assert(enabled && m); rgb_mode=m;}
static bool process_record_keychron_common(uint16_t k,keyrecord_t *r){(void)k;(void)r;++common;return true;}
static void tap_code16(uint16_t c){assert(c==S(G(KC_4)));++mac_shots;}
#include "mock.inc"
#include "hooks.h"
#include "test_addresses.inc"
static void tick(uint32_t ms){now=ms;housekeeping_task_user();}
static bool transition(int row,int col,bool down){
    uint32_t bit=1u<<col;
    assert(matrix_is_on(row,col)!=down);
    mat[row]^=bit;raw_matrix[row]=mat[row];
    bool pass=should_process_keypress();
    if(pass){
        ++actions;
        keyrecord_t r={.event={.key={.row=row,.col=col},.pressed=down}};
        if(pre_process_record_user(0x69,&r)) process_record_user(0x69,&r);
    }
    housekeeping_task_user();
    return pass;
}
static void tap(int r,int c,bool pass){
    assert(transition(r,c,true)==pass); assert(transition(r,c,false)==pass);
}
static bool rgb(const int i,int r,int g,int b){
    return pwm[i][0]==r && pwm[i][1]==g && pwm[i][2]==b;
}
static void check_blink_train(uint32_t start) {
    int rapid=0,slow=0,rapid_on=0,slow_on=0;
    bool was_lit=false;
    for(int t=0;t<15000;t++){
        if(t==3347 || t==12050) {
            // Simulate Keychron restoring a disabled lighting profile.
            enabled=false; rgb_mode=9;
        }
        tick(start+t);
        assert(fitting && enabled && rgb_mode==RGB_MATRIX_SOLID_COLOR);
        // The core effect runs first, the basic user hook runs last and
        // returns false to stop Keychron from replacing our overlay.
        rgb_matrix_set_color_all(255,255,255);
        assert(!rgb_matrix_indicators_user());
        bool lit=!rgb(55,0,0,2);
        bool amber=t>=10000;
        if(lit && !was_lit){if(amber) ++slow;else ++rapid;}
        if(lit){if(amber) ++slow_on;else ++rapid_on;}
        was_lit=lit;
        assert(lit==(amber?t%1000<450:t%500<160));
        for(int i=0;i<108;i++){
            if(!lit){assert(rgb(i,0,0,2));continue;}
            if(i==17){assert(amber?rgb(i,184,76,4):rgb(i,64,148,178));continue;}
            if(i<15-t/1000){assert(amber?rgb(i,184,76,4):rgb(i,12,156,120));continue;}
            if(i<15){assert(amber?rgb(i,23,5,0):rgb(i,2,14,22));continue;}
            assert(amber?rgb(i,138,42,2):rgb(i,8,88,120));
        }
    }
    assert(rapid==20 && slow==5 && rapid_on==20*160 && slow_on==5*450);
    printf("PASS transport %u: %d cyan + %d amber, 15,000 ms x 108 LEDs.\n",mode,rapid,slow);
}
#include "test_listening.inc"
int main(void){
    FILE *f=fopen("led_map.bin","rb"); assert(f);
    assert(fread(g_led_config.matrix_co,sizeof(g_led_config.matrix_co),1,f)==1);fclose(f);
    assert(g_led_config.matrix_co[0][18]==17 && g_led_config.matrix_co[0][14]==13);
    assert(!fitting && !transport_changes && enabled);
    for(unsigned t=1;t<=4;t*=2){
        mode=t;
        for(int layer=1;layer<=3;layer+=2){
            assert(transition(5,12,true));fn=layer;tap(0,18,true);
            fn=0;assert(transition(5,12,false));assert(!fitting);
        }
        // Chorded presses and old releases must never be interrupted.
        assert(transition(2,4,true));tap(0,18,true);assert(transition(2,4,false));
        mods=4;tap(0,18,true);mods=0;weak=1;tap(0,18,true);weak=0;
        oneshot=8;tap(0,18,true);oneshot=0;oneshot_locked=2;tap(0,18,true);oneshot_locked=0;
        assert(!fitting);
        now=t==2 ? UINT32_MAX-7000 : 0;
        uint32_t start=now, before=actions;
        tap(0,18,false);
        assert(fitting && glint_led==NO_LED);
        int count=0;
        uint32_t renewed=start;
        for(unsigned row=0;row<6;++row)for(unsigned col=0;col<20;++col){
            if(g_led_config.matrix_co[row][col]==NO_LED)continue;
            tick(++count+start);tap(row,col,false);
            if(row==0 && col==18) renewed=now;
            assert(fit_started==renewed);
        }
        assert(count==108 && actions==before && transport_changes==0 && mac_shots==0);
        tick(start+15000);assert(fitting);
        tick(renewed+15000);assert(!fitting && enabled && rgb_mode==11);

        // Restart from amber, then restart again just before the new timeout.
        start=now=(t==2?UINT32_MAX-14000:now);
        tap(0,18,false);
        tick(start+12000);assert(!rgb_matrix_indicators_user() && rgb(17,184,76,4));
        tap(0,18,false);assert(!rgb_matrix_indicators_user() && rgb(17,64,148,178));
        tick(start+15000);assert(fitting);
        tick(start+26999);assert(fitting);
        tap(0,18,false);
        check_blink_train(start+26999);
        tick(start+41999);assert(!fitting && enabled && rgb_mode==11 && actions==before);
        tap(2,4,true);
    }
    // Hold a shortcut key over timeout. Bouncing raw contact at 15 s
    // must extend the guard even if QMK hasn't debounced it yet.
    now=0;tap(0,18,false);tick(14990);raw_matrix[3]=1u<<13;tick(15000);assert(fitting);
    tick(15006);assert(!transition(3,13,true));tick(30000);
    for(uint32_t t=30000;t<31000;++t){
        tick(t);
        assert(fitting && !rgb_matrix_indicators_user());
        assert(rgb(g_led_config.matrix_co[3][13],176,50,0) && rgb(17,176,50,0));
        assert(rgb(50,86,22,0) && rgb(0,86,22,0));
    }
    assert(!transition(3,13,false));tick(31023);assert(fitting);tick(31024);assert(!fitting);
    tap(1,17,true);assert(glint_led==36);assert(rgb_matrix_indicators_user() && pwm[36][2]==92);
    tick(31284);assert(glint_led==NO_LED);
    // A held triangle must not retrigger the timer or leak a release.
    now=0;assert(!transition(0,18,true));tick(20000);assert(fitting);
    assert(!transition(0,18,false));tick(20025);assert(!fitting);
    // A cap being fitted may still be down. Renew through the all-clear
    // guard, even if the first timer elapsed. A held triangle never repeats.
    now=0;tap(0,18,false);tick(14999);assert(!transition(2,19,true));
    tick(15010);assert(!transition(0,18,true));assert(fit_started==15010);
    tick(16000);assert(!transition(2,19,false));tap(0,17,false);
    tick(29000);assert(!transition(0,18,false));assert(fit_started==15010);
    tick(30009);assert(fitting);tick(30010);assert(!fitting && rgb_mode==11);
    // First-scan concurrent macro key and triangle are both discarded.
    now=0;mat[0]=raw_matrix[0]=(1u<<18)|(1u<<19);
    assert(!should_process_keypress());assert(fitting);
    assert(!transition(0,18,false));assert(!transition(0,19,false));
    tick(15000);assert(!fitting);
    // Circle and the Mac-specific screenshot remain functional outside pause.
    mode=TRANSPORT_USB;tap(0,17,true);assert(mode==TRANSPORT_P2P4 && transport_changes==1);
    tap(0,14,true);assert(mac_shots==1);
    tap(0,17,true);assert(mode==TRANSPORT_USB && transport_changes==2);
    tap(0,14,true);assert(mac_shots==1);
    // Lighting-off and low-battery paths, plus glint coverage.
    enabled=false;brightness=15;now=0;tap(0,18,false);assert(enabled);
    assert(rgb_mode==RGB_MATRIX_SOLID_COLOR && !rgb_matrix_indicators_user() && rgb(20,8,88,120));
    tick(12000);tap(0,18,false);check_blink_train(12000);
    tick(27000);assert(!enabled && brightness==15 && rgb_mode==11);
    tap(1,17,true);assert(glint_led==NO_LED);
    battery_low=true;mode=TRANSPORT_P2P4;now=0;tap(0,18,false);assert(!enabled && fitting);
    assert(rgb_matrix_indicators_user());tick(15000);assert(!enabled && !fitting);
    battery_low=false;enabled=true;brightness=92;
    int glints=0;
    for(int row=0;row<6;++row)for(int col=0;col<20;++col){
        if(g_led_config.matrix_co[row][col]==NO_LED)continue;
        keyrecord_t r={.event={.key={.row=row,.col=col},.pressed=true}};
        fit_pad_glint(&r);
        if(glint_led!=NO_LED){++glints;assert(row!=0&&!(row==3&&col==13));}
        tick(now+260);
    }
    assert(glints==17 && sleep_resets>0);
    // Between a receiver press and release, even a transport change must
    // consume the matching release. The adjacent key must still pass through.
    keyrecord_t capture={.event={.key={.row=0,.col=14},.pressed=true}};
    unsigned prior=mac_shots;
    mode=TRANSPORT_P2P4;
    assert(!process_record_user(0,&capture) && mac_shots==prior+1);
    capture.event.pressed=false;mode=TRANSPORT_USB;
    assert(!process_record_user(0,&capture));
    mode=TRANSPORT_BLUETOOTH;capture.event.pressed=true;
    assert(process_record_user(0,&capture) && mac_shots==prior+1);
    capture.event.key.col=15;mode=TRANSPORT_P2P4;
    assert(process_record_user(0,&capture) && mac_shots==prior+1);
    // No cable or no enumerated interface means no switch back to USB.
    cable=false;tap(0,17,true);assert(mode==TRANSPORT_P2P4);
    cable=true;USB_DRIVER.state=0;tap(0,17,true);assert(mode==TRANSPORT_P2P4);
    USB_DRIVER.state=USB_SUSPENDED;tap(0,17,true);assert(mode==TRANSPORT_USB);
    mode=TRANSPORT_BLUETOOTH;tap(0,17,true);assert(mode==TRANSPORT_BLUETOOTH);
    assert(!nchar);test_addresses();
    test_listening();
    puts("PASS: 108 switches on USB/2.4 GHz/Bluetooth, 15 countdown steps, clock wrap, idle timeout, release guard, raw bounce, simultaneous keys, Fn/modifiers, Circle, screenshot, 17 glints, disabled RGB and critical battery");
}
