// ATRAC9 (.at9) wave decoder, built on LibAtrac9 (see libatrac9/README.txt).
//
// An .at9 file is a RIFF/WAVE container: a WAVE_FORMAT_EXTENSIBLE "fmt "
// chunk carrying the ATRAC9 sub-format GUID and four bytes of codec
// configuration, a "fact" chunk with the real sample count and the encoder
// delay, and a "data" chunk made of fixed-size superframes. Games that ship
// PS Vita voices use it (Fate/hollow ataraxia's voice patch does), normally
// through the Windows plugin kratrac9.dll.
#include "Atrac9WaveDecoder.h"

#include "StorageIntf.h"
#include "WaveIntf.h"

#include <algorithm>
#include <cstdint>
#include <cstring>
#include <memory>
#include <vector>

extern "C" {
#include "libatrac9/libatrac9.h"
}

namespace {
    const tjs_uint64 MaxFileSize = 256u * 1024u * 1024u;

    const std::uint8_t Atrac9Guid[16] = { 0xD2, 0x42, 0xE1, 0x47, 0xBA, 0x36,
                                          0x8D, 0x4D, 0x88, 0xFC, 0x61, 0x65,
                                          0x4F, 0x8C, 0x83, 0x6C };

    inline std::uint32_t ReadLE32(const std::uint8_t *p) {
        return static_cast<std::uint32_t>(p[0]) |
            (static_cast<std::uint32_t>(p[1]) << 8) |
            (static_cast<std::uint32_t>(p[2]) << 16) |
            (static_cast<std::uint32_t>(p[3]) << 24);
    }

    inline std::uint16_t ReadLE16(const std::uint8_t *p) {
        return static_cast<std::uint16_t>(p[0] | (p[1] << 8));
    }

    class Atrac9WaveDecoder : public tTVPWaveDecoder {
        std::vector<std::uint8_t> File; // the whole .at9 file
        size_t DataOffset = 0; // start of the superframes in File
        size_t SuperframeCount = 0;
        std::uint8_t ConfigData[ATRAC9_CONFIG_DATA_SIZE] = {};
        Atrac9CodecInfo Info{};
        void *Handle = nullptr;
        tTVPWaveFormat Format{};

        tjs_uint64 EncoderDelay = 0; // samples to drop at the very start
        tjs_uint64 Position = 0; // next sample granule Render returns

        std::vector<short> Pcm; // one decoded superframe, interleaved
        size_t PcmPos = 0; // read position in Pcm, in sample granules
        size_t PcmLen = 0; // valid sample granules in Pcm
        size_t NextSuperframe = 0; // next superframe to decode
        tjs_uint64 Discard = 0; // decoded granules to drop before output

        size_t SuperframeSamples() const {
            return static_cast<size_t>(Info.frameSamples) *
                static_cast<size_t>(Info.framesInSuperframe);
        }

        bool ResetCodec() {
            if(Handle)
                Atrac9ReleaseHandle(Handle);
            Handle = Atrac9GetHandle();
            return Handle && Atrac9InitDecoder(Handle, ConfigData) == 0;
        }

        // Decodes the next superframe into Pcm. False at the end of the data
        // or on a damaged frame.
        bool DecodeSuperframe() {
            if(NextSuperframe >= SuperframeCount)
                return false;
            const std::uint8_t *in = File.data() + DataOffset +
                NextSuperframe * static_cast<size_t>(Info.superframeSize);
            int remaining = Info.superframeSize;
            short *out = Pcm.data();
            for(int frame = 0; frame < Info.framesInSuperframe; ++frame) {
                int used = 0;
                if(Atrac9Decode(Handle, in, out, &used) != 0 || used <= 0 ||
                   used > remaining)
                    return false;
                in += used;
                remaining -= used;
                out += static_cast<size_t>(Info.frameSamples) * Info.channels;
            }
            ++NextSuperframe;
            PcmPos = 0;
            PcmLen = SuperframeSamples();
            return true;
        }

    public:
        ~Atrac9WaveDecoder() override {
            if(Handle)
                Atrac9ReleaseHandle(Handle);
        }

        bool Open(const ttstr &storagename) {
            std::unique_ptr<tTJSBinaryStream> stream(
                TVPCreateStream(storagename, TJS_BS_READ));
            if(!stream)
                return false;
            const tjs_uint64 size = stream->GetSize();
            if(size < 12 || size > MaxFileSize)
                return false;

            // Reject anything that is not RIFF/WAVE before reading it all.
            std::uint8_t head[12];
            if(stream->Read(head, sizeof(head)) != sizeof(head) ||
               std::memcmp(head, "RIFF", 4) != 0 ||
               std::memcmp(head + 8, "WAVE", 4) != 0)
                return false;
            File.resize(static_cast<size_t>(size));
            std::memcpy(File.data(), head, sizeof(head));
            const tjs_uint rest = static_cast<tjs_uint>(size - sizeof(head));
            if(stream->Read(File.data() + sizeof(head), rest) != rest)
                return false;
            stream.reset();

            bool haveFormat = false, haveFact = false;
            size_t dataSize = 0;
            std::uint32_t factSamples = 0, factDelay = 0;
            for(size_t pos = 12; pos + 8 <= File.size();) {
                const std::uint8_t *chunk = File.data() + pos;
                const size_t available = File.size() - pos - 8;
                const size_t length =
                    std::min<size_t>(ReadLE32(chunk + 4), available);
                const std::uint8_t *body = chunk + 8;
                if(std::memcmp(chunk, "fmt ", 4) == 0) {
                    // tag(2) channels(2) rate(4) bytes/s(4) align(2) bits(2)
                    // cbSize(2) samplesPerBlock(2) mask(4) guid(16)
                    // version(4) config(4)
                    if(length < 48 || ReadLE16(body) != 0xFFFE ||
                       std::memcmp(body + 24, Atrac9Guid, 16) != 0)
                        return false;
                    std::memcpy(ConfigData, body + 44, sizeof(ConfigData));
                    haveFormat = true;
                } else if(std::memcmp(chunk, "fact", 4) == 0) {
                    // samples(4) input+overlap delay(4) encoder delay(4)
                    if(length >= 4) {
                        factSamples = ReadLE32(body);
                        haveFact = true;
                    }
                    if(length >= 12)
                        factDelay = ReadLE32(body + 8);
                } else if(std::memcmp(chunk, "data", 4) == 0) {
                    DataOffset = pos + 8;
                    dataSize = length;
                    break; // nothing useful follows the audio data
                }
                pos += 8 + length + (length & 1);
            }
            if(!haveFormat || dataSize == 0)
                return false;

            if(!ResetCodec() || Atrac9GetCodecInfo(Handle, &Info) != 0)
                return false;
            if(Info.channels <= 0 || Info.samplingRate <= 0 ||
               Info.superframeSize <= 0 || Info.framesInSuperframe <= 0 ||
               Info.frameSamples <= 0)
                return false;
            SuperframeCount =
                dataSize / static_cast<size_t>(Info.superframeSize);
            if(SuperframeCount == 0)
                return false;
            Pcm.resize(SuperframeSamples() * Info.channels);

            const tjs_uint64 decodable =
                static_cast<tjs_uint64>(SuperframeCount) * SuperframeSamples();
            EncoderDelay = std::min<tjs_uint64>(factDelay, decodable);
            tjs_uint64 total = decodable - EncoderDelay;
            if(haveFact && factSamples != 0)
                total = std::min<tjs_uint64>(total, factSamples);

            Format.SamplesPerSec = static_cast<tjs_uint>(Info.samplingRate);
            Format.Channels = static_cast<tjs_uint>(Info.channels);
            Format.BitsPerSample = 16;
            Format.BytesPerSample = 2;
            Format.TotalSamples = total;
            Format.TotalTime = total * 1000 / Format.SamplesPerSec;
            Format.SpeakerConfig = 0;
            Format.IsFloat = false;
            Format.Seekable = true;

            Discard = EncoderDelay;
            return true;
        }

        void GetFormat(tTVPWaveFormat &format) override { format = Format; }

        bool Render(void *buf, tjs_uint bufsamplelen,
                    tjs_uint &rendered) override {
            auto *out = static_cast<short *>(buf);
            tjs_uint done = 0;
            while(done < bufsamplelen && Position < Format.TotalSamples) {
                if(PcmPos >= PcmLen && !DecodeSuperframe())
                    break;
                size_t available = PcmLen - PcmPos;
                if(Discard) {
                    const size_t skip =
                        static_cast<size_t>(std::min<tjs_uint64>(Discard,
                                                                 available));
                    PcmPos += skip;
                    Discard -= skip;
                    continue;
                }
                const size_t count = static_cast<size_t>(std::min<tjs_uint64>(
                    std::min<tjs_uint64>(available, bufsamplelen - done),
                    Format.TotalSamples - Position));
                std::memcpy(out + static_cast<size_t>(done) * Format.Channels,
                            Pcm.data() + PcmPos * Format.Channels,
                            count * Format.Channels * sizeof(short));
                PcmPos += count;
                Position += count;
                done += static_cast<tjs_uint>(count);
            }
            rendered = done;
            return done == bufsamplelen; // false once the sound has ended
        }

        bool SetPosition(tjs_uint64 samplepos) override {
            if(samplepos > Format.TotalSamples)
                return false;
            if(!ResetCodec())
                return false;
            // Each frame overlaps the previous one, so decoding restarts one
            // superframe early and that warm-up output is dropped.
            const tjs_uint64 target = samplepos + EncoderDelay;
            size_t superframe = static_cast<size_t>(target / SuperframeSamples());
            if(superframe > 0)
                --superframe;
            NextSuperframe = superframe;
            Discard = target - static_cast<tjs_uint64>(superframe) *
                                   SuperframeSamples();
            PcmPos = PcmLen = 0;
            Position = samplepos;
            return true;
        }
    };
} // namespace

tTVPWaveDecoder *Atrac9WaveDecoderCreator::Create(const ttstr &storagename,
                                                  const ttstr &extension) {
    // Only these two extensions carry ATRAC9 in practice; checking them
    // first avoids opening every other sound twice.
    if(extension != TJS_W(".at9") && extension != TJS_W(".wav"))
        return nullptr;
    try {
        auto decoder = std::make_unique<Atrac9WaveDecoder>();
        if(decoder->Open(storagename))
            return decoder.release();
    } catch(...) {
        // unreadable storage: let the other decoders report it
    }
    return nullptr;
}
