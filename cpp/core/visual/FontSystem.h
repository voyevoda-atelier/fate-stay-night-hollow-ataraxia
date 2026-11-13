
#ifndef __FONT_SYSTEM_H__
#define __FONT_SYSTEM_H__

#include "tjsCommHead.h"
#include "tvpfontstruc.h"
#include "tjsHashSearch.h"
#include <string>

class tTVPWStringHash {
public:
    static tjs_uint32 Make(const ttstr &val) {
        const tjs_char *ptr = val.c_str();
        if(*ptr == 0)
            return 0;
        tjs_uint32 v = 0;
        while(*ptr) {
            v += *ptr;
            v += (v << 10);
            v ^= (v >> 6);
            ptr++;
        }
        v += (v << 3);
        v ^= (v >> 11);
        v += (v << 15);
        if(!v)
            v = (tjs_uint32)-1;
        return v;
    }
};

class FontSystem {
    bool FontNamesInit;
    tTJSHashTable<ttstr, tjs_int, tTVPWStringHash> TVPFontNames;

    tTVPFont DefaultFont;
    bool DefaultLOGFONTCreated;

    void InitFontNames();
    //---------------------------------------------------------------------------
    void AddFont(const ttstr &name);
    //---------------------------------------------------------------------------
    bool FontExists(const ttstr &name);

    void ConstructDefaultFont();

public:
    FontSystem();

    // Makes a font registered after start-up (Font.addFont / System.addFont)
    // visible to GetBeingFont's existence check. The list of existing fonts is
    // otherwise built only once, so a face shipped by the game and requested
    // by its plain name was treated as missing and replaced by the default
    // font.
    void NotifyFontAdded(const ttstr &name) { AddFont(name); }
    ttstr GetBeingFont(ttstr fonts);
    [[nodiscard]] const tTVPFont &GetDefaultFont() const { return DefaultFont; }
};

#endif // __FONT_SYSTEM_H__
