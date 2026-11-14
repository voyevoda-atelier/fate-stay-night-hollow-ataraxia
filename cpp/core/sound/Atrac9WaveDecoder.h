#pragma once

#include "WaveIntf.h"

// Plays ATRAC9 sounds (.at9, RIFF/WAVE container). See the .cpp file.
class Atrac9WaveDecoderCreator : public tTVPWaveDecoderCreator {
public:
    tTVPWaveDecoder *Create(const ttstr &storagename,
                            const ttstr &extension) override;
};
