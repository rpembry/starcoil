// SPDX-License-Identifier: GPL-2.0-or-later
// Exercise the exact pre-processing hook, including swallowed releases.
static bool edge(uint8_t row,uint8_t col,bool down) {
    keyrecord_t r={.event={.key={.row=row,.col=col},.pressed=down}};
    return pre_process_record_user(row==2 ? 0x7825 : 0x0f,&r);
}
static void clear_test(void) {
    mods=weak=oneshot=oneshot_locked=fn=0;
    caps_test=false;
    nchar=report_count=0;
    captured[0]=0;
}
static void check_text(const char *wanted) {
    assert(nchar==strlen(wanted) && !strcmp(captured,wanted));
    assert(!strpbrk(captured," \r\n\t") && report_count==2);
    assert(reports[0]==0 && reports[1]==(mods | weak | oneshot));
}
static void test_addresses(void){
    unsigned trials=0;
    for (unsigned t=1;t<=4;t*=2) for (int layer=1;layer<=3;layer+=2) {
        mode=t;
        for (int caps=0;caps<2;caps++) for(int early=0;early<2;early++) {
            for (int which=0;which<9;which++) {
                clear_test();fn=layer;caps_test=caps;
                if (which==1) mods=2;
                if (which==2) mods=32;
                if (which==3) mods=34;
                if (which==4) weak=2;
                if (which==5) oneshot=32;
                if (which==6) mat[4]=1u<<13;
                if (which==7) mat[4]=1;
                const uint8_t a=mods,b=weak,c=oneshot;
                int row=which==8?3:2, col=which==8?9:4;
                assert(!edge(row,col,true));
                assert(!edge(row,col,true)); // no auto-repeat
                assert(a==mods && b==weak && c==oneshot);
                check_text(which==0 ? ADDRESS_PERSONAL : which==8 ? ADDRESS_L : ADDRESS_WORK);
                if (early) fn=mods=weak=oneshot=0;
                mat[4]=0;
                assert(!edge(row,col,false));
                assert(report_count==2);
                trials++;
            }
        }
        clear_test();
        assert(edge(2,4,true)); fn=layer; assert(edge(2,4,false));fn=0;
        assert(edge(3,9,true));fn=layer;assert(edge(3,9,false));
        mods=2;
        assert(edge(3,9,true) && edge(3,9,false));
        assert(edge(3,4,true) && edge(3,4,false));
        assert(edge(4,8,true) && edge(4,8,false));
        mods=0; assert(edge(4,8,true) && edge(4,8,false));
        for(int i=0;i<8;i++) {
            if((1<<i)&MOD_MASK_SHIFT)continue;
            mods=1<<i;
            assert(edge(2,4,true)&&edge(2,4,false));
            assert(edge(3,9,true)&&edge(3,9,false));
        }
        assert(!nchar&&!report_count);
        clear_test();
        fn=layer;
        assert(!edge(2,4,true));assert(!edge(3,9,true));fn=0;
        assert(!edge(3,9,false));assert(!edge(2,4,false));
        assert(!strcmp(captured,ADDRESS_PERSONAL ADDRESS_L));
    }
    clear_test();
    mat[5]=1u<<12; assert(!edge(3,9,true));mat[5]=0;assert(!edge(3,9,false));check_text(ADDRESS_L);clear_test();
    printf("PASS %u address tests, both Fn layers and Shift sides, Caps Lock, early and late releases, rollover, modifiers, no submit or repeat.\n",trials);
}
