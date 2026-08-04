// GENERATED — do not hand-edit. Regenerate: python3 bin/extract_menu_tree.py
// Derived: oss-deluge@79229339 src/deluge/gui/ui/menus.cpp +
// l10n/english.json + l10n/seven_segment.json
// Cross-reference: Deluge Guidebook 4.0 (official 4.x); community
// 1.3.0 source is authoritative for this device.

export interface MenuNode {
  id: string;
  name: string;
  /** what the 4-char 7-seg window shows for this entry */
  short: string;
  /** contents populated at runtime on-device (not statically known) */
  dynamic?: boolean;
  children?: MenuNode[];
}

/** One root per device context — [SHIFT]+SELECT = SETTINGS from
 * anywhere; bare SELECT press = the context editor root, resumed
 * at the last-visited item. */
export const MENU_FOREST: Record<string, MenuNode> = {
  "SETTINGS": {
    "id": "SETTINGS",
    "name": "Settings",
    "short": "SETT",
    "children": [
      {
        "id": "CV",
        "name": "CV",
        "short": "CV"
      },
      {
        "id": "GATE",
        "name": "GATE",
        "short": "GATE"
      },
      {
        "id": "TRIGGER CLOCK",
        "name": "Trigger clock",
        "short": "TCLO",
        "children": [
          {
            "id": "INPUT",
            "name": "Input",
            "short": "IN",
            "children": [
              {
                "id": "PPQN",
                "name": "PPQN",
                "short": "PPQN"
              },
              {
                "id": "AUTO-START",
                "name": "Auto-start",
                "short": "AUTO"
              }
            ]
          },
          {
            "id": "OUTPUT",
            "name": "Output",
            "short": "OUT",
            "children": [
              {
                "id": "PPQN",
                "name": "PPQN",
                "short": "PPQN"
              }
            ]
          }
        ]
      },
      {
        "id": "MIDI",
        "name": "MIDI",
        "short": "MIDI",
        "children": [
          {
            "id": "CLOCK",
            "name": "Clock",
            "short": "CLK",
            "children": [
              {
                "id": "OUTPUT",
                "name": "Output",
                "short": "OUT"
              },
              {
                "id": "INPUT",
                "name": "Input",
                "short": "IN"
              },
              {
                "id": "TEMPO MAGNITUDE MATCHING",
                "name": "Tempo magnitude matching",
                "short": "MAGN"
              }
            ]
          },
          {
            "id": "MIDI-FOLLOW",
            "name": "Midi-Follow",
            "short": "FOLO",
            "children": [
              {
                "id": "CHANNEL",
                "name": "Channel",
                "short": "CHAN",
                "children": [
                  {
                    "id": "CHANNEL A",
                    "name": "Channel A",
                    "short": "A"
                  },
                  {
                    "id": "CHANNEL B",
                    "name": "Channel B",
                    "short": "B"
                  },
                  {
                    "id": "CHANNEL C",
                    "name": "Channel C",
                    "short": "C"
                  },
                  {
                    "id": "CHANNEL TRACK**",
                    "name": "Channel Track**",
                    "short": "TR"
                  },
                  {
                    "id": "CHANNEL TRACK**",
                    "name": "Channel Track**",
                    "short": "TR"
                  },
                  {
                    "id": "CHANNEL TRACK**",
                    "name": "Channel Track**",
                    "short": "TR"
                  },
                  {
                    "id": "CHANNEL TRACK**",
                    "name": "Channel Track**",
                    "short": "TR"
                  },
                  {
                    "id": "CHANNEL TRACK**",
                    "name": "Channel Track**",
                    "short": "TR"
                  },
                  {
                    "id": "CHANNEL TRACK**",
                    "name": "Channel Track**",
                    "short": "TR"
                  },
                  {
                    "id": "CHANNEL TRACK**",
                    "name": "Channel Track**",
                    "short": "TR"
                  },
                  {
                    "id": "CHANNEL TRACK**",
                    "name": "Channel Track**",
                    "short": "TR"
                  },
                  {
                    "id": "CHANNEL TRACK**",
                    "name": "Channel Track**",
                    "short": "TR"
                  },
                  {
                    "id": "CHANNEL TRACK**",
                    "name": "Channel Track**",
                    "short": "TR"
                  },
                  {
                    "id": "CHANNEL TRACK**",
                    "name": "Channel Track**",
                    "short": "TR"
                  },
                  {
                    "id": "CHANNEL TRACK**",
                    "name": "Channel Track**",
                    "short": "TR"
                  },
                  {
                    "id": "CHANNEL TRACK**",
                    "name": "Channel Track**",
                    "short": "TR"
                  },
                  {
                    "id": "CHANNEL TRACK**",
                    "name": "Channel Track**",
                    "short": "TR"
                  },
                  {
                    "id": "CHANNEL TRACK**",
                    "name": "Channel Track**",
                    "short": "TR"
                  },
                  {
                    "id": "CHANNEL TRACK**",
                    "name": "Channel Track**",
                    "short": "TR"
                  }
                ]
              },
              {
                "id": "KIT ROOT NOTE",
                "name": "Kit Root Note",
                "short": "KIT"
              },
              {
                "id": "FEEDBACK",
                "name": "Feedback",
                "short": "FEED",
                "children": [
                  {
                    "id": "CHANNEL",
                    "name": "Channel",
                    "short": "CHAN"
                  },
                  {
                    "id": "AUTOMATION FEEDBACK",
                    "name": "Automation Feedback",
                    "short": "AUTO"
                  },
                  {
                    "id": "FILTER RESPONSES",
                    "name": "Filter Responses",
                    "short": "FLTR"
                  }
                ]
              },
              {
                "id": "DISPLAY PARAM",
                "name": "Display Param",
                "short": "DISP"
              }
            ]
          },
          {
            "id": "SELECT KIT ROW",
            "name": "Select Kit Row",
            "short": "KROW"
          },
          {
            "id": "MIDI-THRU",
            "name": "MIDI-thru",
            "short": "THRU"
          },
          {
            "id": "TRANSPOSE",
            "name": "TRANSPOSE",
            "short": "TRAN"
          },
          {
            "id": "TAKEOVER",
            "name": "TAKEOVER",
            "short": "TOVR"
          },
          {
            "id": "COMMANDS",
            "name": "Commands",
            "short": "CMD",
            "children": [
              {
                "id": "PLAY",
                "name": "PLAY",
                "short": "PLAY"
              },
              {
                "id": "RESTART",
                "name": "Restart",
                "short": "REST"
              },
              {
                "id": "RECORD",
                "name": "Record",
                "short": "REC"
              },
              {
                "id": "TAP TEMPO",
                "name": "Tap tempo",
                "short": "TAP"
              },
              {
                "id": "UNDO",
                "name": "UNDO",
                "short": "UNDO"
              },
              {
                "id": "REDO",
                "name": "REDO",
                "short": "REDO"
              },
              {
                "id": "LOOP",
                "name": "LOOP",
                "short": "LOOP"
              },
              {
                "id": "LAYERING LOOP",
                "name": "LAYERING loop",
                "short": "LAYE"
              },
              {
                "id": "FILL",
                "name": "Fill",
                "short": "FILL"
              },
              {
                "id": "TRANSPOSE",
                "name": "TRANSPOSE",
                "short": "TRAN"
              },
              {
                "id": "LOAD NEXT SONG",
                "name": "LOAD NEXT SONG",
                "short": "SONG"
              },
              {
                "id": "SHIFT",
                "name": "SHIFT",
                "short": "SHFT"
              }
            ]
          },
          {
            "id": "DIFFERENTIATE INPUTS",
            "name": "Differentiate inputs",
            "short": "DIFF"
          },
          {
            "id": "DEVICES",
            "name": "Devices",
            "short": "DEVI",
            "dynamic": true
          }
        ]
      },
      {
        "id": "DEFAULTS",
        "name": "DEFAULTS",
        "short": "DEFA",
        "children": [
          {
            "id": "UI",
            "name": "UI",
            "short": "UI",
            "children": [
              {
                "id": "ACCESSIBILITY",
                "name": "Accessibility",
                "short": "ACCE",
                "children": [
                  {
                    "id": "SHORTCUTS",
                    "name": "Shortcuts",
                    "short": "SHOR"
                  },
                  {
                    "id": "MENU HIGHLIGHTING",
                    "name": "Menu Highlighting",
                    "short": "HIGH"
                  }
                ]
              },
              {
                "id": "SONG",
                "name": "Song",
                "short": "SONG",
                "children": [
                  {
                    "id": "LAYOUT",
                    "name": "Layout",
                    "short": "LAYT"
                  },
                  {
                    "id": "GRID",
                    "name": "Grid",
                    "short": "GRID",
                    "children": [
                      {
                        "id": "DEFAULT ACTIVE MODE",
                        "name": "Default active mode",
                        "short": "DEFM"
                      },
                      {
                        "id": "SELECT IN GREEN MODE",
                        "name": "Select in green mode",
                        "short": "GREE"
                      },
                      {
                        "id": "EMPTY PADS",
                        "name": "Empty pads",
                        "short": "EMPT",
                        "children": [
                          {
                            "id": "UNARM",
                            "name": "Unarm",
                            "short": "UNAR"
                          },
                          {
                            "id": "CREATE + RECORD",
                            "name": "Create + Record",
                            "short": "CREA"
                          }
                        ]
                      }
                    ]
                  }
                ]
              },
              {
                "id": "KEYBOARD",
                "name": "Keyboard",
                "short": "KBD",
                "children": [
                  {
                    "id": "LAYOUT",
                    "name": "Layout",
                    "short": "LAYT"
                  },
                  {
                    "id": "SIDEBAR CONTROLS",
                    "name": "Sidebar controls",
                    "short": "CTRL",
                    "children": [
                      {
                        "id": "MOMENTARY VELOCITY",
                        "name": "Momentary Velocity",
                        "short": "MVEL"
                      },
                      {
                        "id": "MOMENTARY MODWHEEL",
                        "name": "Momentary Modwheel",
                        "short": "MMOD"
                      }
                    ]
                  },
                  {
                    "id": "FAVOURITES",
                    "name": "Favourites",
                    "short": "FAV"
                  }
                ]
              },
              {
                "id": "CLIP TYPE",
                "name": "Clip Type",
                "short": "CLIP",
                "children": [
                  {
                    "id": "NEW CLIP TYPE",
                    "name": "New Clip Type",
                    "short": "TYPE"
                  },
                  {
                    "id": "USE LAST CLIP TYPE",
                    "name": "Use Last Clip Type",
                    "short": "LAST"
                  }
                ]
              },
              {
                "id": "USE SHARPS (#)",
                "name": "Use Sharps (#)",
                "short": "SHRP"
              }
            ]
          },
          {
            "id": "AUTOMATION",
            "name": "AUTOMATION",
            "short": "AUTO",
            "children": [
              {
                "id": "INTERPOLATION",
                "name": "Interpolation",
                "short": "INTE"
              },
              {
                "id": "CLEAR",
                "name": "Clear",
                "short": "CLEA"
              },
              {
                "id": "SHIFT",
                "name": "Shift",
                "short": "SHIF"
              },
              {
                "id": "NUDGE NOTE",
                "name": "Nudge Note",
                "short": "NUDG"
              },
              {
                "id": "DISABLE AUDITION PAD SHORTCUTS",
                "name": "Disable Audition Pad Shortcuts",
                "short": "SCUT"
              }
            ]
          },
          {
            "id": "TEMPO",
            "name": "TEMPO",
            "short": "TEMP"
          },
          {
            "id": "SWING AMOUNT",
            "name": "Swing amount",
            "short": "SWIA"
          },
          {
            "id": "SWING INTERVAL",
            "name": "Swing interval",
            "short": "SWII"
          },
          {
            "id": "KEY",
            "name": "KEY",
            "short": "KEY"
          },
          {
            "id": "SCALE",
            "name": "Scale",
            "short": "SCAL",
            "children": [
              {
                "id": "INIT SCALE",
                "name": "Init scale",
                "short": "INIT"
              },
              {
                "id": "ACTIVE SCALES",
                "name": "Active scales",
                "short": "ACTI"
              }
            ]
          },
          {
            "id": "VELOCITY",
            "name": "VELOCITY",
            "short": "VELO"
          },
          {
            "id": "RESOLUTION",
            "name": "RESOLUTION",
            "short": "RESO"
          },
          {
            "id": "BEND RANGE",
            "name": "Bend range",
            "short": "BEND"
          },
          {
            "id": "METRONOME",
            "name": "METRONOME",
            "short": "METR"
          },
          {
            "id": "PATCH CABLE POLARITY",
            "name": "Patch cable polarity",
            "short": "POLA"
          },
          {
            "id": "STARTUP SONG",
            "name": "Startup song",
            "short": "SONG"
          },
          {
            "id": "PAD BRIGHTNESS",
            "name": "PAD BRIGHTNESS",
            "short": "BRIG"
          },
          {
            "id": "SAMPLE SLICE MODE",
            "name": "Sample Slice Mode",
            "short": "SLIM"
          },
          {
            "id": "HIGH CPU INDICATOR",
            "name": "High CPU Indicator",
            "short": "CPU"
          },
          {
            "id": "HOLD PRESS TIME",
            "name": "Hold Press Time",
            "short": "HOLD"
          }
        ]
      },
      {
        "id": "PADS",
        "name": "PADS",
        "short": "PADS",
        "children": [
          {
            "id": "SHORTCUTS VERSION",
            "name": "Shortcuts version",
            "short": "SHOR"
          },
          {
            "id": "KEYBOARD FOR TEXT",
            "name": "Keyboard for text",
            "short": "KEYB"
          },
          {
            "id": "COLOURS",
            "name": "COLOURS",
            "short": "COLO",
            "children": [
              {
                "id": "ACTIVE COLOUR",
                "name": "Active Colour",
                "short": "ACTI",
                "dynamic": false
              },
              {
                "id": "STOPPED COLOUR",
                "name": "Stopped Colour",
                "short": "STOP",
                "dynamic": false
              },
              {
                "id": "MUTED COLOUR",
                "name": "Muted Colour",
                "short": "MUTE",
                "dynamic": false
              },
              {
                "id": "SOLO COLOUR",
                "name": "Solo Colour",
                "short": "SOLO",
                "dynamic": false
              },
              {
                "id": "FILL COLOUR",
                "name": "Fill Colour",
                "short": "FILL",
                "dynamic": false
              },
              {
                "id": "ONCE COLOUR",
                "name": "Once Colour",
                "short": "ONCE",
                "dynamic": false
              }
            ]
          }
        ]
      },
      {
        "id": "SAMPLE PREVIEW",
        "name": "Sample preview",
        "short": "PREV"
      },
      {
        "id": "PLAY-CURSOR",
        "name": "Play-cursor",
        "short": "CURS"
      },
      {
        "id": "RECORDING",
        "name": "Recording",
        "short": "RECO",
        "children": [
          {
            "id": "COUNT-IN BARS",
            "name": "Count-in bars",
            "short": "COUN"
          },
          {
            "id": "QUANTIZATION",
            "name": "Quantization",
            "short": "QUAN"
          },
          {
            "id": "LOOP MARGINS",
            "name": "Loop margins",
            "short": "MARG"
          },
          {
            "id": "SAMPLING MONITORING",
            "name": "Sampling monitoring",
            "short": "MONI"
          },
          {
            "id": "THRESHOLD RECORDING",
            "name": "Threshold Recording",
            "short": "THRE",
            "children": [
              {
                "id": "MODE",
                "name": "MODE",
                "short": "MODE"
              }
            ]
          },
          {
            "id": "LOOP COMMAND",
            "name": "Loop command",
            "short": "LOOP"
          }
        ]
      },
      {
        "id": "COMMUNITY FEATURES",
        "name": "Community features",
        "short": "FEAT"
      },
      {
        "id": "BATTERY LEVEL",
        "name": "Battery level",
        "short": "BATT"
      },
      {
        "id": "FIRMWARE VERSION",
        "name": "Firmware version",
        "short": "FIRM"
      }
    ]
  },
  "SONG": {
    "id": "SONG",
    "name": "Song",
    "short": "SONG",
    "children": [
      {
        "id": "MASTER",
        "name": "Master",
        "short": "MSTR",
        "children": [
          {
            "id": "VOLUME",
            "name": "Volume",
            "short": "VOLU"
          },
          {
            "id": "PAN",
            "name": "PAN",
            "short": "PAN"
          }
        ]
      },
      {
        "id": "FILTERS",
        "name": "Filters",
        "short": "FLTR",
        "children": [
          {
            "id": "LPF",
            "name": "LPF",
            "short": "LPF",
            "children": [
              {
                "id": "LPF MODE",
                "name": "Lpf Mode",
                "short": "LPF",
                "dynamic": false
              },
              {
                "id": "FREQUENCY",
                "name": "Frequency",
                "short": "FREQ"
              },
              {
                "id": "RESONANCE",
                "name": "Resonance",
                "short": "RESO"
              },
              {
                "id": "MORPH",
                "name": "Morph",
                "short": "MORP"
              }
            ]
          },
          {
            "id": "HPF",
            "name": "HPF",
            "short": "HPF",
            "children": [
              {
                "id": "HPF MODE",
                "name": "Hpf Mode",
                "short": "HPF",
                "dynamic": false
              },
              {
                "id": "FREQUENCY",
                "name": "Frequency",
                "short": "FREQ"
              },
              {
                "id": "RESONANCE",
                "name": "Resonance",
                "short": "RESO"
              },
              {
                "id": "MORPH",
                "name": "Morph",
                "short": "MORP"
              }
            ]
          },
          {
            "id": "FILTER ROUTING",
            "name": "Filter Routing",
            "short": "FILT",
            "dynamic": false
          }
        ]
      },
      {
        "id": "FX",
        "name": "FX",
        "short": "FX",
        "children": [
          {
            "id": "EQ",
            "name": "EQ",
            "short": "EQ"
          },
          {
            "id": "DELAY",
            "name": "DELAY",
            "short": "DELA",
            "children": [
              {
                "id": "AMOUNT",
                "name": "AMOUNT",
                "short": "AMOU"
              },
              {
                "id": "PINGPONG",
                "name": "Pingpong",
                "short": "PING"
              },
              {
                "id": "SYNC",
                "name": "SYNC",
                "short": "SYNC"
              },
              {
                "id": "RATE",
                "name": "RATE",
                "short": "RATE"
              },
              {
                "id": "TYPE",
                "name": "TYPE",
                "short": "TYPE"
              }
            ]
          },
          {
            "id": "REVERB",
            "name": "REVERB",
            "short": "REVE",
            "children": [
              {
                "id": "AMOUNT",
                "name": "AMOUNT",
                "short": "AMOU"
              },
              {
                "id": "ROOM SIZE",
                "name": "Room size",
                "short": "SIZE"
              },
              {
                "id": "DAMPING",
                "name": "DAMPING",
                "short": "DAMP"
              },
              {
                "id": "WIDTH",
                "name": "WIDTH",
                "short": "WIDT"
              },
              {
                "id": "MODEL",
                "name": "Model",
                "short": "MODE"
              },
              {
                "id": "PAN",
                "name": "PAN",
                "short": "PAN"
              },
              {
                "id": "HPF",
                "name": "HPF",
                "short": "HPF"
              },
              {
                "id": "LPF",
                "name": "LPF",
                "short": "LPF"
              },
              {
                "id": "SIDECHAIN",
                "name": "Sidechain",
                "short": "SIDE",
                "children": [
                  {
                    "id": "VOLUME DUCKING",
                    "name": "Volume ducking",
                    "short": "VOLU"
                  },
                  {
                    "id": "SHAPE",
                    "name": "SHAPE",
                    "short": "TYPE"
                  },
                  {
                    "id": "ATTACK",
                    "name": "ATTACK",
                    "short": "ATTA"
                  },
                  {
                    "id": "RELEASE",
                    "name": "RELEASE",
                    "short": "RELE"
                  },
                  {
                    "id": "SYNC",
                    "name": "SYNC",
                    "short": "SYNC"
                  }
                ]
              }
            ]
          },
          {
            "id": "STUTTER",
            "name": "STUTTER",
            "short": "STUT",
            "children": [
              {
                "id": "RATE",
                "name": "RATE",
                "short": "RATE"
              },
              {
                "id": "DIRECTION",
                "name": "Direction",
                "short": "DIRE"
              },
              {
                "id": "QUANTIZE",
                "name": "QUANTIZE",
                "short": "QTZ"
              }
            ]
          },
          {
            "id": "MOD-FX",
            "name": "Mod-fx",
            "short": "MODU",
            "children": [
              {
                "id": "TYPE",
                "name": "TYPE",
                "short": "TYPE"
              },
              {
                "id": "DEPTH",
                "name": "DEPTH",
                "short": "DEPT"
              },
              {
                "id": "RATE",
                "name": "RATE",
                "short": "RATE"
              },
              {
                "id": "FEEDBACK",
                "name": "FEEDBACK",
                "short": "FEED"
              },
              {
                "id": "OFFSET",
                "name": "OFFSET",
                "short": "OFFS"
              }
            ]
          },
          {
            "id": "DISTORTION",
            "name": "Distortion",
            "short": "DIST",
            "children": [
              {
                "id": "DECIMATION",
                "name": "DECIMATION",
                "short": "DECI"
              },
              {
                "id": "BITCRUSH",
                "name": "Bitcrush",
                "short": "CRUS"
              }
            ]
          }
        ]
      },
      {
        "id": "SWING INTERVAL",
        "name": "Swing interval",
        "short": "SWII"
      },
      {
        "id": "ACTIVE SCALES",
        "name": "Active scales",
        "short": "ACTI"
      },
      {
        "id": "THRESHOLD RECORDING",
        "name": "Threshold Recording",
        "short": "THRE",
        "children": [
          {
            "id": "MODE",
            "name": "MODE",
            "short": "MODE"
          }
        ]
      },
      {
        "id": "CONFIGURE MACROS",
        "name": "Configure Macros",
        "short": "MACR"
      },
      {
        "id": "MIDI LEARN",
        "name": "Midi Learn",
        "short": "MIDI"
      },
      {
        "id": "EXPORT AUDIO",
        "name": "Export Audio",
        "short": "EXPO",
        "children": [
          {
            "id": "START EXPORT",
            "name": "Start Export",
            "short": "STAR"
          },
          {
            "id": "CONFIGURE EXPORT",
            "name": "Configure Export",
            "short": "CONF",
            "children": [
              {
                "id": "NORMALIZATION",
                "name": "Normalization",
                "short": "NORM"
              },
              {
                "id": "EXPORT TO SILENCE",
                "name": "Export to Silence",
                "short": "SILE"
              },
              {
                "id": "SONG FX",
                "name": "Song FX",
                "short": "SONG"
              },
              {
                "id": "OFFLINE RENDERING",
                "name": "Offline Rendering",
                "short": "OFFR"
              },
              {
                "id": "EXPORT MIXDOWN",
                "name": "Export Mixdown",
                "short": "MIXD"
              }
            ]
          }
        ]
      }
    ]
  },
  "SYNTH": {
    "id": "SYNTH",
    "name": "Sound",
    "short": "SOUN",
    "children": [
      {
        "id": "ACTIONS",
        "name": "Actions",
        "short": "ACT",
        "children": [
          {
            "id": "RENAME CLIP",
            "name": "Rename clip",
            "short": "NAME"
          },
          {
            "id": "SAMPLE0 RECORDER",
            "name": "Sample0 Recorder",
            "short": "SAMP",
            "dynamic": false
          },
          {
            "id": "SAMPLE1 RECORDER",
            "name": "Sample1 Recorder",
            "short": "SAMP",
            "dynamic": false
          }
        ]
      },
      {
        "id": "MASTER",
        "name": "Master",
        "short": "MSTR",
        "children": [
          {
            "id": "SYNTH MODE",
            "name": "Synth mode",
            "short": "MODE"
          },
          {
            "id": "VOLUME",
            "name": "Volume",
            "short": "VOLU"
          },
          {
            "id": "PAN",
            "name": "PAN",
            "short": "PAN"
          },
          {
            "id": "MASTER TRANSPOSE",
            "name": "Master transpose",
            "short": "TRAN"
          },
          {
            "id": "VIBRATO",
            "name": "VIBRATO",
            "short": "VIBR"
          }
        ]
      },
      {
        "id": "ARPEGGIATOR",
        "name": "ARPEGGIATOR",
        "short": "ARPE",
        "children": [
          {
            "id": "ENABLED",
            "name": "Enabled",
            "short": "ON"
          },
          {
            "id": "BASIC",
            "name": "Basic",
            "short": "BASI",
            "children": [
              {
                "id": "PRESET",
                "name": "PRESET",
                "short": "PRES"
              },
              {
                "id": "GATE",
                "name": "GATE",
                "short": "GATE"
              },
              {
                "id": "SYNC",
                "name": "SYNC",
                "short": "SYNC"
              },
              {
                "id": "RATE",
                "name": "RATE",
                "short": "RATE"
              }
            ]
          },
          {
            "id": "PATTERN",
            "name": "PATTERN",
            "short": "PATT",
            "children": [
              {
                "id": "OCTAVES",
                "name": "Octaves",
                "short": "OCTA"
              },
              {
                "id": "STEP REPEAT",
                "name": "Step Repeat",
                "short": "REPE"
              },
              {
                "id": "OCTAVE MODE",
                "name": "Octave Mode",
                "short": "OMOD"
              },
              {
                "id": "NOTE MODE",
                "name": "Note Mode",
                "short": "NMOD"
              },
              {
                "id": "NOTE MODE",
                "name": "Note Mode",
                "short": "NMOD"
              },
              {
                "id": "CHORD SIMULATOR",
                "name": "Chord Simulator",
                "short": "CSIM"
              },
              {
                "id": "RHYTHM",
                "name": "Rhythm",
                "short": "RHYT"
              },
              {
                "id": "RHYTHM",
                "name": "Rhythm",
                "short": "RHYT"
              },
              {
                "id": "SEQUENCE LENGTH",
                "name": "Sequence Length",
                "short": "LENG"
              },
              {
                "id": "SEQUENCE LENGTH",
                "name": "Sequence Length",
                "short": "LENG"
              }
            ]
          },
          {
            "id": "MPE",
            "name": "MPE",
            "short": "MPE",
            "children": [
              {
                "id": "VELOCITY",
                "name": "VELOCITY",
                "short": "VELO"
              }
            ]
          },
          {
            "id": "INCLUDE IN KIT ARP",
            "name": "Include in Kit Arp",
            "short": "KARP"
          }
        ]
      },
      {
        "id": "RANDOMIZER",
        "name": "RANDOMIZER",
        "short": "RAND",
        "children": [
          {
            "id": "LOCK RANDOMIZER",
            "name": "Lock Randomizer",
            "short": "LOCK"
          },
          {
            "id": "GATE SPREAD",
            "name": "Gate Spread",
            "short": "GATE"
          },
          {
            "id": "GATE SPREAD",
            "name": "Gate Spread",
            "short": "GATE"
          },
          {
            "id": "OCTAVE SPREAD",
            "name": "Octave Spread",
            "short": "OCTA"
          },
          {
            "id": "OCTAVE SPREAD",
            "name": "Octave Spread",
            "short": "OCTA"
          },
          {
            "id": "VELOCITY SPREAD",
            "name": "Velocity Spread",
            "short": "VELO"
          },
          {
            "id": "VELOCITY SPREAD",
            "name": "Velocity Spread",
            "short": "VELO"
          },
          {
            "id": "RATCHET AMOUNT",
            "name": "Ratchet Amount",
            "short": "RATC"
          },
          {
            "id": "RATCHET AMOUNT",
            "name": "Ratchet Amount",
            "short": "RATC"
          },
          {
            "id": "RATCHET PROBABILITY",
            "name": "Ratchet Probability",
            "short": "RPRO"
          },
          {
            "id": "RATCHET PROBABILITY",
            "name": "Ratchet Probability",
            "short": "RPRO"
          },
          {
            "id": "CHORD POLYPHONY",
            "name": "Chord Polyphony",
            "short": "CHRD"
          },
          {
            "id": "CHORD POLYPHONY",
            "name": "Chord Polyphony",
            "short": "CHRD"
          },
          {
            "id": "CHORD PROBABILITY",
            "name": "Chord Probability",
            "short": "CPRO"
          },
          {
            "id": "CHORD PROBABILITY",
            "name": "Chord Probability",
            "short": "CPRO"
          },
          {
            "id": "NOTE PROBABILITY",
            "name": "Note Probability",
            "short": "NOTE"
          },
          {
            "id": "NOTE PROBABILITY",
            "name": "Note Probability",
            "short": "NOTE"
          },
          {
            "id": "SWAP PROBABILITY",
            "name": "Swap Probability",
            "short": "SWAP"
          },
          {
            "id": "SWAP PROBABILITY",
            "name": "Swap Probability",
            "short": "SWAP"
          },
          {
            "id": "BASS PROBABILITY",
            "name": "Bass Probability",
            "short": "BASS"
          },
          {
            "id": "BASS PROBABILITY",
            "name": "Bass Probability",
            "short": "BASS"
          },
          {
            "id": "GLIDE PROBABILITY",
            "name": "Glide Probability",
            "short": "GLID"
          },
          {
            "id": "GLIDE PROBABILITY",
            "name": "Glide Probability",
            "short": "GLID"
          },
          {
            "id": "REVERSE PROBABILITY",
            "name": "Reverse Probability",
            "short": "RVRS"
          }
        ]
      },
      {
        "id": "AUDIO COMP",
        "name": "Audio Comp",
        "short": "AUDI",
        "dynamic": false
      },
      {
        "id": "SOUND FILTERS",
        "name": "Sound Filters",
        "short": "SOUN",
        "dynamic": false
      },
      {
        "id": "FX",
        "name": "FX",
        "short": "FX",
        "children": [
          {
            "id": "EQ",
            "name": "EQ",
            "short": "EQ"
          },
          {
            "id": "DELAY",
            "name": "DELAY",
            "short": "DELA",
            "children": [
              {
                "id": "AMOUNT",
                "name": "AMOUNT",
                "short": "AMOU"
              },
              {
                "id": "PINGPONG",
                "name": "Pingpong",
                "short": "PING"
              },
              {
                "id": "SYNC",
                "name": "SYNC",
                "short": "SYNC"
              },
              {
                "id": "RATE",
                "name": "RATE",
                "short": "RATE"
              },
              {
                "id": "TYPE",
                "name": "TYPE",
                "short": "TYPE"
              }
            ]
          },
          {
            "id": "REVERB",
            "name": "REVERB",
            "short": "REVE",
            "children": [
              {
                "id": "AMOUNT",
                "name": "AMOUNT",
                "short": "AMOU"
              },
              {
                "id": "ROOM SIZE",
                "name": "Room size",
                "short": "SIZE"
              },
              {
                "id": "DAMPING",
                "name": "DAMPING",
                "short": "DAMP"
              },
              {
                "id": "WIDTH",
                "name": "WIDTH",
                "short": "WIDT"
              },
              {
                "id": "MODEL",
                "name": "Model",
                "short": "MODE"
              },
              {
                "id": "PAN",
                "name": "PAN",
                "short": "PAN"
              },
              {
                "id": "HPF",
                "name": "HPF",
                "short": "HPF"
              },
              {
                "id": "LPF",
                "name": "LPF",
                "short": "LPF"
              },
              {
                "id": "SIDECHAIN",
                "name": "Sidechain",
                "short": "SIDE",
                "children": [
                  {
                    "id": "VOLUME DUCKING",
                    "name": "Volume ducking",
                    "short": "VOLU"
                  },
                  {
                    "id": "SHAPE",
                    "name": "SHAPE",
                    "short": "TYPE"
                  },
                  {
                    "id": "ATTACK",
                    "name": "ATTACK",
                    "short": "ATTA"
                  },
                  {
                    "id": "RELEASE",
                    "name": "RELEASE",
                    "short": "RELE"
                  },
                  {
                    "id": "SYNC",
                    "name": "SYNC",
                    "short": "SYNC"
                  }
                ]
              }
            ]
          },
          {
            "id": "STUTTER",
            "name": "STUTTER",
            "short": "STUT",
            "children": [
              {
                "id": "RATE",
                "name": "RATE",
                "short": "RATE"
              },
              {
                "id": "DIRECTION",
                "name": "Direction",
                "short": "DIRE"
              },
              {
                "id": "QUANTIZE",
                "name": "QUANTIZE",
                "short": "QTZ"
              }
            ]
          },
          {
            "id": "MOD-FX",
            "name": "Mod-fx",
            "short": "MODU",
            "children": [
              {
                "id": "TYPE",
                "name": "TYPE",
                "short": "TYPE"
              },
              {
                "id": "DEPTH",
                "name": "DEPTH",
                "short": "DEPT"
              },
              {
                "id": "RATE",
                "name": "RATE",
                "short": "RATE"
              },
              {
                "id": "FEEDBACK",
                "name": "FEEDBACK",
                "short": "FEED"
              },
              {
                "id": "OFFSET",
                "name": "OFFSET",
                "short": "OFFS"
              }
            ]
          },
          {
            "id": "DISTORTION",
            "name": "Distortion",
            "short": "DIST",
            "children": [
              {
                "id": "SATURATION",
                "name": "SATURATION",
                "short": "SATU"
              },
              {
                "id": "BITCRUSH",
                "name": "Bitcrush",
                "short": "CRUS"
              },
              {
                "id": "DECIMATION",
                "name": "DECIMATION",
                "short": "DECI"
              },
              {
                "id": "WAVEFOLD",
                "name": "Wavefold",
                "short": "FOLD"
              }
            ]
          },
          {
            "id": "NOISE",
            "name": "Noise",
            "short": "NOIS",
            "dynamic": false
          }
        ]
      },
      {
        "id": "SIDECHAIN",
        "name": "Sidechain",
        "short": "SIDE",
        "children": [
          {
            "id": "VOLUME DUCKING",
            "name": "Volume ducking",
            "short": "VOLU"
          },
          {
            "id": "SYNC",
            "name": "SYNC",
            "short": "SYNC"
          },
          {
            "id": "SHAPE",
            "name": "SHAPE",
            "short": "TYPE"
          },
          {
            "id": "SEND TO SIDECHAIN",
            "name": "Send to sidechain",
            "short": "SEND"
          },
          {
            "id": "ATTACK",
            "name": "ATTACK",
            "short": "ATTA"
          },
          {
            "id": "RELEASE",
            "name": "RELEASE",
            "short": "RELE"
          }
        ]
      },
      {
        "id": "SOURCE0",
        "name": "Source0",
        "short": "SOUR",
        "dynamic": false
      },
      {
        "id": "SOURCE1",
        "name": "Source1",
        "short": "SOUR",
        "dynamic": false
      },
      {
        "id": "MODULATOR0",
        "name": "Modulator0",
        "short": "MODU",
        "dynamic": false
      },
      {
        "id": "MODULATOR1",
        "name": "Modulator1",
        "short": "MODU",
        "dynamic": false
      },
      {
        "id": "OSC MIXER",
        "name": "Osc Mixer",
        "short": "OSC",
        "dynamic": false
      },
      {
        "id": "ENV1",
        "name": "Env1",
        "short": "ENV1",
        "dynamic": false
      },
      {
        "id": "ENV2",
        "name": "Env2",
        "short": "ENV2",
        "dynamic": false
      },
      {
        "id": "ENV3",
        "name": "Env3",
        "short": "ENV3",
        "dynamic": false
      },
      {
        "id": "ENV4",
        "name": "Env4",
        "short": "ENV4",
        "dynamic": false
      },
      {
        "id": "LFO1",
        "name": "Lfo1",
        "short": "LFO1",
        "dynamic": false
      },
      {
        "id": "LFO2",
        "name": "Lfo2",
        "short": "LFO2",
        "dynamic": false
      },
      {
        "id": "LFO3",
        "name": "Lfo3",
        "short": "LFO3",
        "dynamic": false
      },
      {
        "id": "LFO4",
        "name": "Lfo4",
        "short": "LFO4",
        "dynamic": false
      },
      {
        "id": "VOICE",
        "name": "VOICE",
        "short": "VOIC",
        "children": [
          {
            "id": "PRIORITY",
            "name": "PRIORITY",
            "short": "PRIO"
          },
          {
            "id": "POLYPHONY",
            "name": "POLYPHONY",
            "short": "POLY"
          },
          {
            "id": "POLYPHONIC VOICE COUNT",
            "name": "Polyphonic Voice Count",
            "short": "POLY",
            "dynamic": false
          },
          {
            "id": "PORTAMENTO",
            "name": "PORTAMENTO",
            "short": "PORT"
          },
          {
            "id": "UNISON",
            "name": "Unison",
            "short": "UNIS",
            "dynamic": false
          }
        ]
      },
      {
        "id": "BEND RANGE",
        "name": "Bend range",
        "short": "BEND"
      },
      {
        "id": "BEND RANGE",
        "name": "Bend range",
        "short": "BEND"
      },
      {
        "id": "MOD MATRIX",
        "name": "Mod matrix",
        "short": "MMTX"
      },
      {
        "id": "PLAY DIRECTION",
        "name": "Play direction",
        "short": "DIRE"
      },
      {
        "id": "MIDI",
        "name": "MIDI",
        "short": "MIDI",
        "children": [
          {
            "id": "CHANNEL",
            "name": "Channel",
            "short": "CHAN"
          },
          {
            "id": "NOTE",
            "name": "Note",
            "short": "NOTE"
          }
        ]
      }
    ]
  },
  "KIT FX": {
    "id": "KIT FX",
    "name": "Kit FX",
    "short": "KIT",
    "children": [
      {
        "id": "ACTIONS",
        "name": "Actions",
        "short": "ACT",
        "children": [
          {
            "id": "EXPORT AUDIO",
            "name": "Export Audio",
            "short": "EXPO",
            "children": [
              {
                "id": "START EXPORT",
                "name": "Start Export",
                "short": "STAR"
              },
              {
                "id": "CONFIGURE EXPORT",
                "name": "Configure Export",
                "short": "CONF",
                "children": [
                  {
                    "id": "KIT FX",
                    "name": "Kit FX",
                    "short": "KIT"
                  },
                  {
                    "id": "NORMALIZATION",
                    "name": "Normalization",
                    "short": "NORM"
                  },
                  {
                    "id": "EXPORT TO SILENCE",
                    "name": "Export to Silence",
                    "short": "SILE"
                  },
                  {
                    "id": "SONG FX",
                    "name": "Song FX",
                    "short": "SONG"
                  },
                  {
                    "id": "OFFLINE RENDERING",
                    "name": "Offline Rendering",
                    "short": "OFFR"
                  }
                ]
              }
            ]
          }
        ]
      },
      {
        "id": "MASTER",
        "name": "Master",
        "short": "MSTR",
        "children": [
          {
            "id": "VOLUME",
            "name": "Volume",
            "short": "VOLU"
          },
          {
            "id": "PAN",
            "name": "PAN",
            "short": "PAN"
          },
          {
            "id": "PITCH",
            "name": "Pitch",
            "short": "PITC"
          }
        ]
      },
      {
        "id": "KIT ARPEGGIATOR",
        "name": "KIT ARPEGGIATOR",
        "short": "KARP",
        "children": [
          {
            "id": "ENABLED",
            "name": "Enabled",
            "short": "ON"
          },
          {
            "id": "BASIC",
            "name": "Basic",
            "short": "BASI",
            "children": [
              {
                "id": "PRESET",
                "name": "PRESET",
                "short": "PRES"
              },
              {
                "id": "GATE",
                "name": "GATE",
                "short": "GATE"
              },
              {
                "id": "SYNC",
                "name": "SYNC",
                "short": "SYNC"
              },
              {
                "id": "RATE",
                "name": "RATE",
                "short": "RATE"
              }
            ]
          },
          {
            "id": "PATTERN",
            "name": "PATTERN",
            "short": "PATT",
            "children": [
              {
                "id": "OCTAVES",
                "name": "Octaves",
                "short": "OCTA"
              },
              {
                "id": "STEP REPEAT",
                "name": "Step Repeat",
                "short": "REPE"
              },
              {
                "id": "OCTAVE MODE",
                "name": "Octave Mode",
                "short": "OMOD"
              },
              {
                "id": "NOTE MODE",
                "name": "Note Mode",
                "short": "NMOD"
              },
              {
                "id": "NOTE MODE",
                "name": "Note Mode",
                "short": "NMOD"
              },
              {
                "id": "CHORD SIMULATOR",
                "name": "Chord Simulator",
                "short": "CSIM"
              },
              {
                "id": "RHYTHM",
                "name": "Rhythm",
                "short": "RHYT"
              },
              {
                "id": "RHYTHM",
                "name": "Rhythm",
                "short": "RHYT"
              },
              {
                "id": "SEQUENCE LENGTH",
                "name": "Sequence Length",
                "short": "LENG"
              },
              {
                "id": "SEQUENCE LENGTH",
                "name": "Sequence Length",
                "short": "LENG"
              }
            ]
          },
          {
            "id": "RANDOMIZER",
            "name": "RANDOMIZER",
            "short": "RAND",
            "children": [
              {
                "id": "LOCK RANDOMIZER",
                "name": "Lock Randomizer",
                "short": "LOCK"
              },
              {
                "id": "GATE SPREAD",
                "name": "Gate Spread",
                "short": "GATE"
              },
              {
                "id": "GATE SPREAD",
                "name": "Gate Spread",
                "short": "GATE"
              },
              {
                "id": "OCTAVE SPREAD",
                "name": "Octave Spread",
                "short": "OCTA"
              },
              {
                "id": "OCTAVE SPREAD",
                "name": "Octave Spread",
                "short": "OCTA"
              },
              {
                "id": "VELOCITY SPREAD",
                "name": "Velocity Spread",
                "short": "VELO"
              },
              {
                "id": "VELOCITY SPREAD",
                "name": "Velocity Spread",
                "short": "VELO"
              },
              {
                "id": "RATCHET AMOUNT",
                "name": "Ratchet Amount",
                "short": "RATC"
              },
              {
                "id": "RATCHET AMOUNT",
                "name": "Ratchet Amount",
                "short": "RATC"
              },
              {
                "id": "RATCHET PROBABILITY",
                "name": "Ratchet Probability",
                "short": "RPRO"
              },
              {
                "id": "RATCHET PROBABILITY",
                "name": "Ratchet Probability",
                "short": "RPRO"
              },
              {
                "id": "CHORD POLYPHONY",
                "name": "Chord Polyphony",
                "short": "CHRD"
              },
              {
                "id": "CHORD POLYPHONY",
                "name": "Chord Polyphony",
                "short": "CHRD"
              },
              {
                "id": "CHORD PROBABILITY",
                "name": "Chord Probability",
                "short": "CPRO"
              },
              {
                "id": "CHORD PROBABILITY",
                "name": "Chord Probability",
                "short": "CPRO"
              },
              {
                "id": "NOTE PROBABILITY",
                "name": "Note Probability",
                "short": "NOTE"
              },
              {
                "id": "NOTE PROBABILITY",
                "name": "Note Probability",
                "short": "NOTE"
              },
              {
                "id": "SWAP PROBABILITY",
                "name": "Swap Probability",
                "short": "SWAP"
              },
              {
                "id": "SWAP PROBABILITY",
                "name": "Swap Probability",
                "short": "SWAP"
              },
              {
                "id": "BASS PROBABILITY",
                "name": "Bass Probability",
                "short": "BASS"
              },
              {
                "id": "BASS PROBABILITY",
                "name": "Bass Probability",
                "short": "BASS"
              },
              {
                "id": "GLIDE PROBABILITY",
                "name": "Glide Probability",
                "short": "GLID"
              },
              {
                "id": "GLIDE PROBABILITY",
                "name": "Glide Probability",
                "short": "GLID"
              },
              {
                "id": "REVERSE PROBABILITY",
                "name": "Reverse Probability",
                "short": "RVRS"
              }
            ]
          }
        ]
      },
      {
        "id": "AUDIO COMP",
        "name": "Audio Comp",
        "short": "AUDI",
        "dynamic": false
      },
      {
        "id": "FILTERS",
        "name": "Filters",
        "short": "FLTR",
        "children": [
          {
            "id": "LPF",
            "name": "LPF",
            "short": "LPF",
            "children": [
              {
                "id": "LPF MODE",
                "name": "Lpf Mode",
                "short": "LPF",
                "dynamic": false
              },
              {
                "id": "FREQUENCY",
                "name": "Frequency",
                "short": "FREQ"
              },
              {
                "id": "RESONANCE",
                "name": "Resonance",
                "short": "RESO"
              },
              {
                "id": "MORPH",
                "name": "Morph",
                "short": "MORP"
              }
            ]
          },
          {
            "id": "HPF",
            "name": "HPF",
            "short": "HPF",
            "children": [
              {
                "id": "HPF MODE",
                "name": "Hpf Mode",
                "short": "HPF",
                "dynamic": false
              },
              {
                "id": "FREQUENCY",
                "name": "Frequency",
                "short": "FREQ"
              },
              {
                "id": "RESONANCE",
                "name": "Resonance",
                "short": "RESO"
              },
              {
                "id": "MORPH",
                "name": "Morph",
                "short": "MORP"
              }
            ]
          },
          {
            "id": "FILTER ROUTING",
            "name": "Filter Routing",
            "short": "FILT",
            "dynamic": false
          }
        ]
      },
      {
        "id": "FX",
        "name": "FX",
        "short": "FX",
        "children": [
          {
            "id": "EQ",
            "name": "EQ",
            "short": "EQ"
          },
          {
            "id": "DELAY",
            "name": "DELAY",
            "short": "DELA",
            "children": [
              {
                "id": "AMOUNT",
                "name": "AMOUNT",
                "short": "AMOU"
              },
              {
                "id": "PINGPONG",
                "name": "Pingpong",
                "short": "PING"
              },
              {
                "id": "SYNC",
                "name": "SYNC",
                "short": "SYNC"
              },
              {
                "id": "RATE",
                "name": "RATE",
                "short": "RATE"
              },
              {
                "id": "TYPE",
                "name": "TYPE",
                "short": "TYPE"
              }
            ]
          },
          {
            "id": "REVERB",
            "name": "REVERB",
            "short": "REVE",
            "children": [
              {
                "id": "AMOUNT",
                "name": "AMOUNT",
                "short": "AMOU"
              },
              {
                "id": "ROOM SIZE",
                "name": "Room size",
                "short": "SIZE"
              },
              {
                "id": "DAMPING",
                "name": "DAMPING",
                "short": "DAMP"
              },
              {
                "id": "WIDTH",
                "name": "WIDTH",
                "short": "WIDT"
              },
              {
                "id": "MODEL",
                "name": "Model",
                "short": "MODE"
              },
              {
                "id": "PAN",
                "name": "PAN",
                "short": "PAN"
              },
              {
                "id": "HPF",
                "name": "HPF",
                "short": "HPF"
              },
              {
                "id": "LPF",
                "name": "LPF",
                "short": "LPF"
              },
              {
                "id": "SIDECHAIN",
                "name": "Sidechain",
                "short": "SIDE",
                "children": [
                  {
                    "id": "VOLUME DUCKING",
                    "name": "Volume ducking",
                    "short": "VOLU"
                  },
                  {
                    "id": "SHAPE",
                    "name": "SHAPE",
                    "short": "TYPE"
                  },
                  {
                    "id": "ATTACK",
                    "name": "ATTACK",
                    "short": "ATTA"
                  },
                  {
                    "id": "RELEASE",
                    "name": "RELEASE",
                    "short": "RELE"
                  },
                  {
                    "id": "SYNC",
                    "name": "SYNC",
                    "short": "SYNC"
                  }
                ]
              }
            ]
          },
          {
            "id": "STUTTER",
            "name": "STUTTER",
            "short": "STUT",
            "children": [
              {
                "id": "RATE",
                "name": "RATE",
                "short": "RATE"
              },
              {
                "id": "DIRECTION",
                "name": "Direction",
                "short": "DIRE"
              },
              {
                "id": "QUANTIZE",
                "name": "QUANTIZE",
                "short": "QTZ"
              }
            ]
          },
          {
            "id": "MOD-FX",
            "name": "Mod-fx",
            "short": "MODU",
            "children": [
              {
                "id": "TYPE",
                "name": "TYPE",
                "short": "TYPE"
              },
              {
                "id": "DEPTH",
                "name": "DEPTH",
                "short": "DEPT"
              },
              {
                "id": "RATE",
                "name": "RATE",
                "short": "RATE"
              },
              {
                "id": "FEEDBACK",
                "name": "FEEDBACK",
                "short": "FEED"
              },
              {
                "id": "OFFSET",
                "name": "OFFSET",
                "short": "OFFS"
              }
            ]
          },
          {
            "id": "DISTORTION",
            "name": "Distortion",
            "short": "DIST",
            "children": [
              {
                "id": "DECIMATION",
                "name": "DECIMATION",
                "short": "DECI"
              },
              {
                "id": "BITCRUSH",
                "name": "Bitcrush",
                "short": "CRUS"
              }
            ]
          }
        ]
      },
      {
        "id": "SIDECHAIN",
        "name": "Sidechain",
        "short": "SIDE",
        "children": [
          {
            "id": "VOLUME DUCKING",
            "name": "Volume ducking",
            "short": "VOLU"
          },
          {
            "id": "SYNC",
            "name": "SYNC",
            "short": "SYNC"
          },
          {
            "id": "SHAPE",
            "name": "SHAPE",
            "short": "TYPE"
          },
          {
            "id": "ATTACK",
            "name": "ATTACK",
            "short": "ATTA"
          },
          {
            "id": "RELEASE",
            "name": "RELEASE",
            "short": "RELE"
          }
        ]
      }
    ]
  },
  "AUDIO": {
    "id": "AUDIO",
    "name": "Audio clip",
    "short": "AUDI",
    "children": [
      {
        "id": "ACTIONS",
        "name": "Actions",
        "short": "ACT",
        "children": [
          {
            "id": "SET CLIP LENGTH EQUAL TO SAMPLE LENGTH",
            "name": "Set Clip Length Equal to Sample Length",
            "short": "LEN"
          }
        ]
      },
      {
        "id": "AUDIO SOURCE",
        "name": "Audio source",
        "short": "AUDI"
      },
      {
        "id": "SPECIFIC TRACK",
        "name": "Specific Track",
        "short": "TRAK"
      },
      {
        "id": "MASTER",
        "name": "Master",
        "short": "MSTR",
        "children": [
          {
            "id": "VOLUME",
            "name": "Volume",
            "short": "VOLU"
          },
          {
            "id": "PAN",
            "name": "PAN",
            "short": "PAN"
          }
        ]
      },
      {
        "id": "AUDIO COMP",
        "name": "Audio Comp",
        "short": "AUDI",
        "dynamic": false
      },
      {
        "id": "FILTERS",
        "name": "Filters",
        "short": "FLTR",
        "children": [
          {
            "id": "LPF",
            "name": "LPF",
            "short": "LPF",
            "children": [
              {
                "id": "LPF MODE",
                "name": "Lpf Mode",
                "short": "LPF",
                "dynamic": false
              },
              {
                "id": "FREQUENCY",
                "name": "Frequency",
                "short": "FREQ"
              },
              {
                "id": "RESONANCE",
                "name": "Resonance",
                "short": "RESO"
              },
              {
                "id": "MORPH",
                "name": "Morph",
                "short": "MORP"
              }
            ]
          },
          {
            "id": "HPF",
            "name": "HPF",
            "short": "HPF",
            "children": [
              {
                "id": "HPF MODE",
                "name": "Hpf Mode",
                "short": "HPF",
                "dynamic": false
              },
              {
                "id": "FREQUENCY",
                "name": "Frequency",
                "short": "FREQ"
              },
              {
                "id": "RESONANCE",
                "name": "Resonance",
                "short": "RESO"
              },
              {
                "id": "MORPH",
                "name": "Morph",
                "short": "MORP"
              }
            ]
          },
          {
            "id": "FILTER ROUTING",
            "name": "Filter Routing",
            "short": "FILT",
            "dynamic": false
          }
        ]
      },
      {
        "id": "FX",
        "name": "FX",
        "short": "FX",
        "children": [
          {
            "id": "EQ",
            "name": "EQ",
            "short": "EQ"
          },
          {
            "id": "DELAY",
            "name": "DELAY",
            "short": "DELA",
            "children": [
              {
                "id": "AMOUNT",
                "name": "AMOUNT",
                "short": "AMOU"
              },
              {
                "id": "PINGPONG",
                "name": "Pingpong",
                "short": "PING"
              },
              {
                "id": "SYNC",
                "name": "SYNC",
                "short": "SYNC"
              },
              {
                "id": "RATE",
                "name": "RATE",
                "short": "RATE"
              },
              {
                "id": "TYPE",
                "name": "TYPE",
                "short": "TYPE"
              }
            ]
          },
          {
            "id": "REVERB",
            "name": "REVERB",
            "short": "REVE",
            "children": [
              {
                "id": "AMOUNT",
                "name": "AMOUNT",
                "short": "AMOU"
              },
              {
                "id": "ROOM SIZE",
                "name": "Room size",
                "short": "SIZE"
              },
              {
                "id": "DAMPING",
                "name": "DAMPING",
                "short": "DAMP"
              },
              {
                "id": "WIDTH",
                "name": "WIDTH",
                "short": "WIDT"
              },
              {
                "id": "MODEL",
                "name": "Model",
                "short": "MODE"
              },
              {
                "id": "PAN",
                "name": "PAN",
                "short": "PAN"
              },
              {
                "id": "HPF",
                "name": "HPF",
                "short": "HPF"
              },
              {
                "id": "LPF",
                "name": "LPF",
                "short": "LPF"
              },
              {
                "id": "SIDECHAIN",
                "name": "Sidechain",
                "short": "SIDE",
                "children": [
                  {
                    "id": "VOLUME DUCKING",
                    "name": "Volume ducking",
                    "short": "VOLU"
                  },
                  {
                    "id": "SHAPE",
                    "name": "SHAPE",
                    "short": "TYPE"
                  },
                  {
                    "id": "ATTACK",
                    "name": "ATTACK",
                    "short": "ATTA"
                  },
                  {
                    "id": "RELEASE",
                    "name": "RELEASE",
                    "short": "RELE"
                  },
                  {
                    "id": "SYNC",
                    "name": "SYNC",
                    "short": "SYNC"
                  }
                ]
              }
            ]
          },
          {
            "id": "STUTTER",
            "name": "STUTTER",
            "short": "STUT",
            "children": [
              {
                "id": "RATE",
                "name": "RATE",
                "short": "RATE"
              },
              {
                "id": "DIRECTION",
                "name": "Direction",
                "short": "DIRE"
              },
              {
                "id": "QUANTIZE",
                "name": "QUANTIZE",
                "short": "QTZ"
              }
            ]
          },
          {
            "id": "MOD-FX",
            "name": "Mod-fx",
            "short": "MODU",
            "children": [
              {
                "id": "TYPE",
                "name": "TYPE",
                "short": "TYPE"
              },
              {
                "id": "DEPTH",
                "name": "DEPTH",
                "short": "DEPT"
              },
              {
                "id": "RATE",
                "name": "RATE",
                "short": "RATE"
              },
              {
                "id": "FEEDBACK",
                "name": "FEEDBACK",
                "short": "FEED"
              },
              {
                "id": "OFFSET",
                "name": "OFFSET",
                "short": "OFFS"
              }
            ]
          },
          {
            "id": "DISTORTION",
            "name": "Distortion",
            "short": "DIST",
            "children": [
              {
                "id": "SATURATION",
                "name": "SATURATION",
                "short": "SATU"
              },
              {
                "id": "BITCRUSH",
                "name": "Bitcrush",
                "short": "CRUS"
              },
              {
                "id": "DECIMATION",
                "name": "DECIMATION",
                "short": "DECI"
              }
            ]
          }
        ]
      },
      {
        "id": "SIDECHAIN",
        "name": "Sidechain",
        "short": "SIDE",
        "children": [
          {
            "id": "VOLUME DUCKING",
            "name": "Volume ducking",
            "short": "VOLU"
          },
          {
            "id": "SYNC",
            "name": "SYNC",
            "short": "SYNC"
          },
          {
            "id": "SHAPE",
            "name": "SHAPE",
            "short": "TYPE"
          },
          {
            "id": "ATTACK",
            "name": "ATTACK",
            "short": "ATTA"
          },
          {
            "id": "RELEASE",
            "name": "RELEASE",
            "short": "RELE"
          }
        ]
      },
      {
        "id": "SAMPLE",
        "name": "Sample",
        "short": "SAMP",
        "children": [
          {
            "id": "FILE0 SELECTOR",
            "name": "File0 Selector",
            "short": "FILE",
            "dynamic": false
          },
          {
            "id": "TRANSPOSE",
            "name": "TRANSPOSE",
            "short": "TRAN"
          },
          {
            "id": "REVERSE",
            "name": "REVERSE",
            "short": "REVE"
          },
          {
            "id": "SAMPLE0 PITCH SPEED",
            "name": "Sample0 Pitch Speed",
            "short": "SAMP",
            "dynamic": false
          },
          {
            "id": "WAVEFORM",
            "name": "WAVEFORM",
            "short": "WAVE"
          },
          {
            "id": "INTERPOLATION",
            "name": "INTERPOLATION",
            "short": "INTE"
          }
        ]
      },
      {
        "id": "ATTACK",
        "name": "ATTACK",
        "short": "ATTA"
      },
      {
        "id": "PRIORITY",
        "name": "PRIORITY",
        "short": "PRIO"
      }
    ]
  },
  "MIDI/CV": {
    "id": "MIDI/CV",
    "name": "MIDI instr",
    "short": "MIDI",
    "children": [
      {
        "id": "DEVICE DEFINITION",
        "name": "Device Definition",
        "short": "DEVI",
        "children": [
          {
            "id": "FILE LINKED",
            "name": "File Linked",
            "short": "LINK"
          }
        ]
      },
      {
        "id": "MIDI PROGRAM",
        "name": "MIDI Program",
        "short": "MIDI"
      },
      {
        "id": "ARPEGGIATOR",
        "name": "ARPEGGIATOR",
        "short": "ARPE",
        "children": [
          {
            "id": "ENABLED",
            "name": "Enabled",
            "short": "ON"
          },
          {
            "id": "BASIC",
            "name": "Basic",
            "short": "BASI",
            "children": [
              {
                "id": "PRESET",
                "name": "PRESET",
                "short": "PRES"
              },
              {
                "id": "GATE",
                "name": "GATE",
                "short": "GATE"
              },
              {
                "id": "SYNC",
                "name": "SYNC",
                "short": "SYNC"
              },
              {
                "id": "RATE",
                "name": "RATE",
                "short": "RATE"
              }
            ]
          },
          {
            "id": "PATTERN",
            "name": "PATTERN",
            "short": "PATT",
            "children": [
              {
                "id": "OCTAVES",
                "name": "Octaves",
                "short": "OCTA"
              },
              {
                "id": "STEP REPEAT",
                "name": "Step Repeat",
                "short": "REPE"
              },
              {
                "id": "OCTAVE MODE",
                "name": "Octave Mode",
                "short": "OMOD"
              },
              {
                "id": "NOTE MODE",
                "name": "Note Mode",
                "short": "NMOD"
              },
              {
                "id": "NOTE MODE",
                "name": "Note Mode",
                "short": "NMOD"
              },
              {
                "id": "CHORD SIMULATOR",
                "name": "Chord Simulator",
                "short": "CSIM"
              },
              {
                "id": "RHYTHM",
                "name": "Rhythm",
                "short": "RHYT"
              },
              {
                "id": "RHYTHM",
                "name": "Rhythm",
                "short": "RHYT"
              },
              {
                "id": "SEQUENCE LENGTH",
                "name": "Sequence Length",
                "short": "LENG"
              },
              {
                "id": "SEQUENCE LENGTH",
                "name": "Sequence Length",
                "short": "LENG"
              }
            ]
          },
          {
            "id": "MPE",
            "name": "MPE",
            "short": "MPE",
            "children": [
              {
                "id": "VELOCITY",
                "name": "VELOCITY",
                "short": "VELO"
              }
            ]
          },
          {
            "id": "INCLUDE IN KIT ARP",
            "name": "Include in Kit Arp",
            "short": "KARP"
          }
        ]
      },
      {
        "id": "RANDOMIZER",
        "name": "RANDOMIZER",
        "short": "RAND",
        "children": [
          {
            "id": "LOCK RANDOMIZER",
            "name": "Lock Randomizer",
            "short": "LOCK"
          },
          {
            "id": "GATE SPREAD",
            "name": "Gate Spread",
            "short": "GATE"
          },
          {
            "id": "GATE SPREAD",
            "name": "Gate Spread",
            "short": "GATE"
          },
          {
            "id": "OCTAVE SPREAD",
            "name": "Octave Spread",
            "short": "OCTA"
          },
          {
            "id": "OCTAVE SPREAD",
            "name": "Octave Spread",
            "short": "OCTA"
          },
          {
            "id": "VELOCITY SPREAD",
            "name": "Velocity Spread",
            "short": "VELO"
          },
          {
            "id": "VELOCITY SPREAD",
            "name": "Velocity Spread",
            "short": "VELO"
          },
          {
            "id": "RATCHET AMOUNT",
            "name": "Ratchet Amount",
            "short": "RATC"
          },
          {
            "id": "RATCHET AMOUNT",
            "name": "Ratchet Amount",
            "short": "RATC"
          },
          {
            "id": "RATCHET PROBABILITY",
            "name": "Ratchet Probability",
            "short": "RPRO"
          },
          {
            "id": "RATCHET PROBABILITY",
            "name": "Ratchet Probability",
            "short": "RPRO"
          },
          {
            "id": "CHORD POLYPHONY",
            "name": "Chord Polyphony",
            "short": "CHRD"
          },
          {
            "id": "CHORD POLYPHONY",
            "name": "Chord Polyphony",
            "short": "CHRD"
          },
          {
            "id": "CHORD PROBABILITY",
            "name": "Chord Probability",
            "short": "CPRO"
          },
          {
            "id": "CHORD PROBABILITY",
            "name": "Chord Probability",
            "short": "CPRO"
          },
          {
            "id": "NOTE PROBABILITY",
            "name": "Note Probability",
            "short": "NOTE"
          },
          {
            "id": "NOTE PROBABILITY",
            "name": "Note Probability",
            "short": "NOTE"
          },
          {
            "id": "SWAP PROBABILITY",
            "name": "Swap Probability",
            "short": "SWAP"
          },
          {
            "id": "SWAP PROBABILITY",
            "name": "Swap Probability",
            "short": "SWAP"
          },
          {
            "id": "BASS PROBABILITY",
            "name": "Bass Probability",
            "short": "BASS"
          },
          {
            "id": "BASS PROBABILITY",
            "name": "Bass Probability",
            "short": "BASS"
          },
          {
            "id": "GLIDE PROBABILITY",
            "name": "Glide Probability",
            "short": "GLID"
          },
          {
            "id": "GLIDE PROBABILITY",
            "name": "Glide Probability",
            "short": "GLID"
          },
          {
            "id": "REVERSE PROBABILITY",
            "name": "Reverse Probability",
            "short": "RVRS"
          }
        ]
      },
      {
        "id": "BEND RANGE",
        "name": "Bend range",
        "short": "BEND"
      },
      {
        "id": "CV 2 SOURCE",
        "name": "CV 2 Source",
        "short": "CV2"
      },
      {
        "id": "SEND Y AS CC1",
        "name": "Send Y as CC1",
        "short": "YM"
      },
      {
        "id": "POLY EXPRESSION TO MONO",
        "name": "Poly Expression to Mono",
        "short": "POLY"
      },
      {
        "id": "PLAY DIRECTION",
        "name": "Play direction",
        "short": "DIRE"
      }
    ]
  },
  "PERFORM": {
    "id": "PERFORM",
    "name": "Perform FX",
    "short": "PERF",
    "children": [
      {
        "id": "EDITING MODE",
        "name": "Editing Mode",
        "short": "EDIT"
      },
      {
        "id": "FILTERS",
        "name": "Filters",
        "short": "FLTR",
        "children": [
          {
            "id": "LPF",
            "name": "LPF",
            "short": "LPF",
            "children": [
              {
                "id": "LPF MODE",
                "name": "Lpf Mode",
                "short": "LPF",
                "dynamic": false
              },
              {
                "id": "FREQUENCY",
                "name": "Frequency",
                "short": "FREQ"
              },
              {
                "id": "RESONANCE",
                "name": "Resonance",
                "short": "RESO"
              },
              {
                "id": "MORPH",
                "name": "Morph",
                "short": "MORP"
              }
            ]
          },
          {
            "id": "HPF",
            "name": "HPF",
            "short": "HPF",
            "children": [
              {
                "id": "HPF MODE",
                "name": "Hpf Mode",
                "short": "HPF",
                "dynamic": false
              },
              {
                "id": "FREQUENCY",
                "name": "Frequency",
                "short": "FREQ"
              },
              {
                "id": "RESONANCE",
                "name": "Resonance",
                "short": "RESO"
              },
              {
                "id": "MORPH",
                "name": "Morph",
                "short": "MORP"
              }
            ]
          },
          {
            "id": "FILTER ROUTING",
            "name": "Filter Routing",
            "short": "FILT",
            "dynamic": false
          }
        ]
      },
      {
        "id": "FX",
        "name": "FX",
        "short": "FX",
        "children": [
          {
            "id": "EQ",
            "name": "EQ",
            "short": "EQ"
          },
          {
            "id": "DELAY",
            "name": "DELAY",
            "short": "DELA",
            "children": [
              {
                "id": "AMOUNT",
                "name": "AMOUNT",
                "short": "AMOU"
              },
              {
                "id": "PINGPONG",
                "name": "Pingpong",
                "short": "PING"
              },
              {
                "id": "SYNC",
                "name": "SYNC",
                "short": "SYNC"
              },
              {
                "id": "RATE",
                "name": "RATE",
                "short": "RATE"
              },
              {
                "id": "TYPE",
                "name": "TYPE",
                "short": "TYPE"
              }
            ]
          },
          {
            "id": "REVERB",
            "name": "REVERB",
            "short": "REVE",
            "children": [
              {
                "id": "AMOUNT",
                "name": "AMOUNT",
                "short": "AMOU"
              },
              {
                "id": "ROOM SIZE",
                "name": "Room size",
                "short": "SIZE"
              },
              {
                "id": "DAMPING",
                "name": "DAMPING",
                "short": "DAMP"
              },
              {
                "id": "WIDTH",
                "name": "WIDTH",
                "short": "WIDT"
              },
              {
                "id": "MODEL",
                "name": "Model",
                "short": "MODE"
              },
              {
                "id": "PAN",
                "name": "PAN",
                "short": "PAN"
              },
              {
                "id": "HPF",
                "name": "HPF",
                "short": "HPF"
              },
              {
                "id": "LPF",
                "name": "LPF",
                "short": "LPF"
              },
              {
                "id": "SIDECHAIN",
                "name": "Sidechain",
                "short": "SIDE",
                "children": [
                  {
                    "id": "VOLUME DUCKING",
                    "name": "Volume ducking",
                    "short": "VOLU"
                  },
                  {
                    "id": "SHAPE",
                    "name": "SHAPE",
                    "short": "TYPE"
                  },
                  {
                    "id": "ATTACK",
                    "name": "ATTACK",
                    "short": "ATTA"
                  },
                  {
                    "id": "RELEASE",
                    "name": "RELEASE",
                    "short": "RELE"
                  },
                  {
                    "id": "SYNC",
                    "name": "SYNC",
                    "short": "SYNC"
                  }
                ]
              }
            ]
          },
          {
            "id": "STUTTER",
            "name": "STUTTER",
            "short": "STUT",
            "children": [
              {
                "id": "RATE",
                "name": "RATE",
                "short": "RATE"
              },
              {
                "id": "DIRECTION",
                "name": "Direction",
                "short": "DIRE"
              },
              {
                "id": "QUANTIZE",
                "name": "QUANTIZE",
                "short": "QTZ"
              }
            ]
          },
          {
            "id": "MOD-FX",
            "name": "Mod-fx",
            "short": "MODU",
            "children": [
              {
                "id": "TYPE",
                "name": "TYPE",
                "short": "TYPE"
              },
              {
                "id": "DEPTH",
                "name": "DEPTH",
                "short": "DEPT"
              },
              {
                "id": "RATE",
                "name": "RATE",
                "short": "RATE"
              },
              {
                "id": "FEEDBACK",
                "name": "FEEDBACK",
                "short": "FEED"
              },
              {
                "id": "OFFSET",
                "name": "OFFSET",
                "short": "OFFS"
              }
            ]
          },
          {
            "id": "DISTORTION",
            "name": "Distortion",
            "short": "DIST",
            "children": [
              {
                "id": "DECIMATION",
                "name": "DECIMATION",
                "short": "DECI"
              },
              {
                "id": "BITCRUSH",
                "name": "Bitcrush",
                "short": "CRUS"
              }
            ]
          }
        ]
      }
    ]
  }
};

export const SETTINGS_TREE: MenuNode = MENU_FOREST["SETTINGS"];
