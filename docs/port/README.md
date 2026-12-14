# Fate/stay night & Fate/hollow ataraxia port: documentation

This folder explains what was done to make two PC visual novels by TYPE-MOON
playable on a phone, and why. It is written for players who want to install
the games, for people who want to port another Kirikiri game, and for anyone
curious about how these games work. The rest of `docs/` belongs to the
upstream engine project and is written in Chinese.

The project is an unofficial fan project. Its current tree contains no game
files: every page assumes you have your own copy of the games. The launcher
icons are the exception: they are composed from the games' title logos
([decisions](decisions.md#launcher-icons-use-the-games-title-logos)). (The git
history inherited from upstream krkr2 contains upstream's test samples,
removed from the tree here; see
[decisions](decisions.md#files-removed-from-the-upstream-tree).)

## Why

Both games are long visual novels, almost all reading, which suits a phone;
their PC editions run on Windows. Their scripts are written for the Kirikiri
engine, whose script language is portable, so a portable reimplementation of
the engine can run the files the player already owns, unchanged; what stands
in the way are engine gaps on Android, which this fork fixes. The current
official editions,
[Fate/stay night REMASTERED](https://store.steampowered.com/app/2396980/Fatestay_night_REMASTERED/)
and
[Fate/hollow ataraxia REMASTERED](https://store.steampowered.com/app/2396990/Fatehollow_ataraxia_REMASTERED/),
are sold on Steam; this port does not replace them and was not tried with
them.

## Scope

| Game | Edition this port targets | Status |
|---|---|---|
| Fate/stay night [Réalta Nua] | Original PC archives + the community Ultimate Edition patch (tested with v1.1.5, English v3.5.2) | Playable from start to finish on Android |
| Fate/hollow ataraxia | The player's PC copy of the game with the community English patch 1.2.0 and PS Vita voice patch 1.0.0 applied | Playable on Android; mini-games not tried |
| Mahoyo (2012 PC edition) | A Kirikiroid2 package of the game | Abandoned after it booted to chapter 1 on an emulator |

**Platforms:** Android (tested on a foldable phone, Android 17, arm64,
and partly on emulators, see below). iOS has not been attempted.

## Using the port

- [Getting started](getting-started.md): from this repository and your own
  copy of a game to the game running on a phone, step by step.

## Games

- [Fate/stay night](games/fate-stay-night.md): files to provide, the Ultimate
  Edition patch, saves and progress, known issues.
- [Fate/hollow ataraxia](games/fate-hollow-ataraxia.md): files to provide,
  encrypted archives, the gallery fix, tickets and progress, known issues.

## Engine and platform

- [The engine](engine.md): what Kirikiri and krkr2 are, where this fork comes
  from, how the code is organised, what we learned.
- [Engine changes](engine-changes.md): one chapter per change made to the
  engine, with the symptom, the cause, the fix, the files and the commit.
- [Decisions](decisions.md): the choices made along the way, with their
  reasons and consequences.
- [Android](android.md): building the APKs, where the app looks for the game,
  permissions, testing on an emulator and on a phone.

## How the work was done

The port was done in November 2026 as a personal hobby project. Its author
chose what to port, provided the games, took the decisions recorded in
[decisions](decisions.md) and checked the results on the phone; an AI
assistant did much of the investigation and wrote most of the engine
changes, the tools and the documentation, under the author's direction. The
first changes were tried on an Android 14 emulator (12 and 13 November
2026), the next twelve directly on the phone. An emulator set up like the
phone (2448×1848, 420 dpi, Android 17) was created only at the end of 13
November or on 14 November (the notes do not say which) and served for the
later work, hollow ataraxia among it. The **Checked** line
of each [engine change](engine-changes.md) says where that change was
verified. Every page says what was verified and what was not.

Continuous integration is not maintained in this fork: upstream's GitHub
workflows were removed, and builds are made and tested by hand.
