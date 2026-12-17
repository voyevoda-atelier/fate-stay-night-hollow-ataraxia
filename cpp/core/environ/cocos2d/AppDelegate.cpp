#include "TVPLog.h"
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>
#include "AppDelegate.h"

#include "MainScene.h"
#include "HostLifecycle.h"
#include "Platform.h"
#if KRKR2_USE_COCOS_UI
#include "ui/MainFileSelectorForm.h"
#endif
#include "ConfigManager/PreferenceDefaults.h"
#include "ConfigManager/LocaleConfigManager.h"

#include "audio/include/AudioEngine.h"

#include "EnvironFileBackendInit.h"
#include "EngineArchiveInit.h"
#include "DialogBackend.h"
#if (CC_TARGET_PLATFORM == CC_PLATFORM_WIN32) ||                               \
    (CC_TARGET_PLATFORM == CC_PLATFORM_MAC) ||                                 \
    (CC_TARGET_PLATFORM == CC_PLATFORM_LINUX)
#include "launch/DesktopLaunch.h"
#endif

// Shared-storage folder of the game this build is dedicated to. It is chosen
// from the Android package name (the process name), so that one native
// library serves every game flavour of the app.
[[maybe_unused]] static std::string DedicatedGameFolder() {
    std::string package;
    if(FILE *f = fopen("/proc/self/cmdline", "rb")) {
        char buf[256];
        const size_t n = fread(buf, 1, sizeof(buf) - 1, f);
        fclose(f);
        buf[n] = 0;
        package = buf; // NUL-terminated: the process name
    }
    const auto endsWith = [&package](const std::string &suffix) {
        return package.size() >= suffix.size() &&
            package.compare(package.size() - suffix.size(), suffix.size(),
                            suffix) == 0;
    };
    if(endsWith(".mahoyo"))
        return "Mahoyo";
    if(endsWith(".fha"))
        return "FateHollowAtaraxia";
    return "FateStayNight";
}

static cocos2d::Size designResolutionSize(960, 640);

extern std::thread::id TVPMainThreadID;

bool TVPCheckStartupArg();

std::string TVPGetCurrentLanguage();

void TVPAppDelegate::applicationWillEnterForeground() {
    TVPOnHostForeground();
    cocos2d::Director::getInstance()->startAnimation();
}

void TVPAppDelegate::applicationDidEnterBackground() {
    TVPOnHostBackground();
    cocos2d::Director::getInstance()->stopAnimation();
}

bool TVPAppDelegate::applicationDidFinishLaunching() {
    TVPMainThreadID = std::this_thread::get_id();
    TVPInitNativeDialogBackend();
    G_CoreLog.debug("App Finish Launching");

    // 文件选择 / 命令行启动会在 StartApplication 之前调用 TVPCheckArchive
    TVPInitEnvironFileBackends();
    TVPInitEngineArchiveCreators();

    // initialize director
    auto director = cocos2d::Director::getInstance();
    auto glview = director->getOpenGLView();
    if(!glview) {
#if (CC_TARGET_PLATFORM == CC_PLATFORM_WIN32) ||                               \
    (CC_TARGET_PLATFORM == CC_PLATFORM_MAC) ||                                 \
    (CC_TARGET_PLATFORM == CC_PLATFORM_LINUX)
        glview = cocos2d::GLViewImpl::createWithRect(
            "krkr2",
            cocos2d::Rect(0, 0, designResolutionSize.width,
                          designResolutionSize.height));
#else
        glview = cocos2d::GLViewImpl::create("krkr2");
#endif
        director->setOpenGLView(glview);
#if CC_TARGET_PLATFORM == CC_PLATFORM_WIN32
        if(HWND hwnd = glview->getWin32Window()) {
            // 添加可调节边框和最大化按钮
            LONG style = GetWindowLong(hwnd, GWL_STYLE);
            style |= WS_THICKFRAME | WS_MAXIMIZEBOX;
            SetWindowLong(hwnd, GWL_STYLE, style);
        }
#endif
    }

#if (CC_TARGET_PLATFORM == CC_PLATFORM_ANDROID ||                              \
     CC_TARGET_PLATFORM == CC_PLATFORM_IOS)
    // Set the design resolution
    cocos2d::Size screenSize = glview->getFrameSize();
    if(screenSize.width < screenSize.height) {
        std::swap(screenSize.width, screenSize.height);
    }
    cocos2d::Size ds = designResolutionSize;
    ds.height = ds.width * screenSize.height / screenSize.width;
    glview->setDesignResolutionSize(screenSize.width, screenSize.height,
                                    ResolutionPolicy::EXACT_FIT);
#else
    // Set the design resolution
    glview->setDesignResolutionSize(designResolutionSize.width,
                                    designResolutionSize.height,
                                    ResolutionPolicy::SHOW_ALL);
    // glview->setFrameSize(designResolutionSize.width * 1.5f,
    //                      designResolutionSize.height * 1.5f);
#endif

    std::vector<std::string> searchPath;

    searchPath.emplace_back("res");

    // set searching path
    cocos2d::FileUtils::getInstance()->setSearchPaths(searchPath);

    // turn on display FPS
    director->setDisplayStats(false);

    // set FPS. the default value is 1.0/60 if you don't call this
    director->setAnimationInterval(1.0f / 60);

    // initialize something
    LocaleConfigManager::GetInstance()->Initialize(TVPGetCurrentLanguage());
    // create a scene. it's an autorelease object
    TVPMainScene *scene = TVPMainScene::CreateInstance();

    // run
    director->runWithScene(scene);

    scene->scheduleOnce(
        [](float dt) {
            TVPMainScene::GetInstance()->unschedule("launch");
            TVPInitializeRuntimePreferences();
#if (CC_TARGET_PLATFORM == CC_PLATFORM_WIN32) ||                               \
    (CC_TARGET_PLATFORM == CC_PLATFORM_MAC) ||                                 \
    (CC_TARGET_PLATFORM == CC_PLATFORM_LINUX)
            // Retain platform startup services (for example optional dump
            // upload).
            TVPCheckStartupArg();
            const auto &target = krkr::launch::DesktopTarget();
            if(!target.empty()) {
                G_CoreLog.info("Direct game startup: {}", target);
                TVPMainScene::GetInstance()->startupFrom(target);
            } else {
#else
            const bool startupHandled = TVPCheckStartupArg();
            // Dedicated-game build: start the game directly instead of
            // showing the file selector when it is found in one of two
            // places. First the app's own storage, <app files dir>/game/,
            // which needs no storage permission. Then a fixed folder on
            // shared storage (see DedicatedGameFolder), easy to copy to
            // over USB but needs the all-files permission.
            std::vector<std::string> gameCandidates;
            for(const std::string &root : TVPGetAppStoragePath())
                gameCandidates.push_back(root + "/game/data.xp3");
            {
                const char *shared = getenv("EXTERNAL_STORAGE");
                gameCandidates.push_back(
                    std::string(shared && *shared ? shared
                                                  : "/storage/emulated/0") +
                    "/" + DedicatedGameFolder() + "/data.xp3");
            }
            std::string bundledGame;
            for(const std::string &candidate : gameCandidates) {
                // open() rather than a metadata check: a file this app
                // may list but not read must not be picked.
                if(FILE *probe = fopen(candidate.c_str(), "rb")) {
                    fclose(probe);
                    bundledGame = candidate;
                    break;
                }
            }
            if(!bundledGame.empty() &&
               TVPMainScene::GetInstance()->startupFrom(bundledGame)) {
                G_CoreLog.info("Direct game startup: {}", bundledGame);
            } else if(!startupHandled) {
#endif
#if KRKR2_USE_COCOS_UI
                TVPMainScene::GetInstance()->pushUIForm(
                    TVPMainFileSelectorForm::create());
#endif
            }
        },
        0, "launch");

    return true;
}

void TVPAppDelegate::initGLContextAttrs() {
    GLContextAttrs glContextAttrs = { 8, 8, 8, 8, 24, 8 };
    cocos2d::GLView::setGLContextAttrs(glContextAttrs);
}


void TVPOpenPatchLibUrl() {
    cocos2d::Application::getInstance()->openURL(
        "https://zeas2.github.io/Kirikiroid2_patch/patch");
}
