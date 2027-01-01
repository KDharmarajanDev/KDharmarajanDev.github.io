// Curated 4-cluster / 9-paper manifest validated against index.html by scripts/check-site.py.
export const RESEARCH_TOUR_DATA = {
  "totalPublicationsOnMainPage": 15,
  "clusters": [
    {
      "id": "interactive-learning",
      "index": 1,
      "shortLabel": "Interactive imitation learning",
      "kicker": "01 / Human-in-the-Loop at Scale",
      "title": "Interactive Imitation Learning",
      "summary": "Interactive imitation learning uses human corrections to improve robot policies over time. Scaling this approach to a fleet means deciding when to intervene and which robot needs help most.",
      "accent": "#64d8ff",
      "papers": [
        {
          "id": "i3l",
          "shortTitle": "I3L",
          "title": "I3L: Iterative Interactive Imitation Learning for Whole-Body Mobile Manipulation",
          "authors": "Wensi Ai*, Christopher Luey*, Karthik Dharmarajan*, Evans Han, Yunfan Jiang, Stef Ren, Jianwen Xie, Jiajun Wu, Li Fei-Fei†, Ruohan Zhang†",
          "venue": "arXiv Preprint 2026",
          "note": "Best Presentation Award, Learn@Deploy Workshop at CoRL 2026",
          "links": [
            {
              "label": "Paper",
              "href": "https://i-3l.github.io/static/paper.pdf"
            },
            {
              "label": "arXiv",
              "href": "https://arxiv.org/abs/2610.17748"
            },
            {
              "label": "Website",
              "href": "https://i-3l.github.io/"
            },
            {
              "label": "Code",
              "href": "https://github.com/i-3l/I3L"
            },
            {
              "label": "Summary",
              "href": "https://x.com/wensi_ai/status/2115885219815493909"
            }
          ]
        },
        {
          "id": "fleet-dagger",
          "shortTitle": "Fleet-DAgger",
          "title": "Fleet-DAgger: Interactive Robot Fleet Learning with Scalable Human Supervision",
          "authors": "Ryan Hoque, Lawrence Yunliang Chen, Satvik Sharma, Karthik Dharmarajan, Brijen Thananjeyan, Pieter Abbeel, Ken Goldberg",
          "venue": "Conference on Robot Learning (CoRL) 2022",
          "note": "Oral Presentation, Top 6.5%",
          "links": [
            {
              "label": "Paper",
              "href": "https://proceedings.mlr.press/v205/hoque23a/hoque23a.pdf"
            },
            {
              "label": "arXiv",
              "href": "https://arxiv.org/abs/2206.14349"
            },
            {
              "label": "Code",
              "href": "https://github.com/BerkeleyAutomation/ifl_benchmark"
            },
            {
              "label": "Summary",
              "href": "https://twitter.com/ryan_hoque/status/1542932195949432832?ref_src=twsrc%5Etfw"
            }
          ]
        }
      ],
      "demo": {
        "title": "Preparing breakfast bowls",
        "fps": 30,
        "frames": 440,
        "startFrame": 1080,
        "takeover": [1187, 1305],
        "graspFrame": 1339,
        "releaseFrame": 1472,
        "robot": "Galaxea R1 Pro",
        "source": "Episode 14 · recorded joints and takeover timing · estimated kitchen and object poses",
        "model": "scene.glb",
        "camera": {
          "center": [
            0.49,
            0.86,
            0.12
          ],
          "halfWidth": 1.22,
          "halfHeight": 1.24,
          "yaw": -0.56,
          "elevation": 0.48
        }
      }
    },
    {
      "id": "open-world",
      "index": 2,
      "shortLabel": "Video generation for open-world manipulation",
      "kicker": "02 / Video Generation to 3D Action",
      "title": "Open-World Robot Manipulation with Video Generation Models",
      "summary": "Video generation can help robots manipulate unfamiliar objects. Tracking objects in generated videos lets a robot estimate how they should move in 3D and plan its own actions accordingly.",
      "accent": "#64d8ff",
      "papers": [
        {
          "id": "dream2flow",
          "shortTitle": "Dream2Flow",
          "title": "Dream2Flow: Bridging Video Generation and Open-World Manipulation with 3D Object Flow",
          "authors": "Karthik Dharmarajan, Wenlong Huang, Jiajun Wu, Li Fei-Fei†, Ruohan Zhang†",
          "venue": "International Conference on Robotics and Automation (ICRA) 2026",
          "note": "Best Paper Award, SRRA Workshop at ICRA 2026",
          "links": [
            {
              "label": "Paper",
              "href": "https://dream2flow.github.io/paper.pdf"
            },
            {
              "label": "arXiv",
              "href": "https://arxiv.org/abs/2512.24766"
            },
            {
              "label": "Website",
              "href": "https://dream2flow.github.io/"
            },
            {
              "label": "Code",
              "href": "https://github.com/KDharmarajanDev/Dream2Flow/"
            },
            {
              "label": "Summary",
              "href": "https://x.com/wenlong_huang/status/2035032566529712244"
            }
          ]
        },
        {
          "id": "chord",
          "shortTitle": "CHORD",
          "title": "Choreographing a World of Dynamic Objects",
          "authors": "Yanzhe Lyu*, Chen Geng*, Karthik Dharmarajan, Yunzhi Zhang, Hadi Alzayer, Shangzhe Wu, Jiajun Wu",
          "venue": "Conference on Computer Vision and Pattern Recognition (CVPR) 2026",
          "note": "",
          "links": [
            {
              "label": "Paper",
              "href": "https://arxiv.org/pdf/2601.04194"
            },
            {
              "label": "arXiv",
              "href": "https://arxiv.org/abs/2601.04194"
            },
            {
              "label": "Website",
              "href": "https://yanzhelyu.github.io/chord/"
            },
            {
              "label": "Code",
              "href": "https://github.com/yanzhelyu/CHORDCode"
            },
            {
              "label": "Summary",
              "href": "https://x.com/gengchen01/status/2012271384010047956"
            }
          ]
        }
      ],
      "demo": {
        "title": "Opening a drawer",
        "fps": 24,
        "frames": 97,
        "model": "scene.glb",
        "robot": "Franka Panda",
        "source": "Smoothed drawer opening · estimated arm poses and cart dimensions",
        "camera": {
          "center": [
            -0.245,
            0.507,
            0.20
          ],
          "halfWidth": 1.095,
          "halfHeight": 0.82,
          "yaw": 0.55,
          "elevation": 0.345
        }
      }
    },
    {
      "id": "cross-embodiment",
      "index": 3,
      "shortLabel": "Cross-embodiment transfer",
      "kicker": "03 / Zero-Shot Policy Transfer",
      "title": "Cross-Embodiment Transfer of Robot Policies",
      "summary": "The goal is to reuse demonstrations and policies across robots with different hardware. Editing images during training or deployment helps a policy adapt to changes in robot appearance and camera viewpoint.",
      "accent": "#38bdf8",
      "papers": [
        {
          "id": "rovi-aug",
          "shortTitle": "RoVi-Aug",
          "title": "RoVi-Aug: Robot and Viewpoint Augmentation for Cross-Embodiment Robot Learning",
          "authors": "Lawrence Yunliang Chen*, Chenfeng Xu*, Karthik Dharmarajan, Zubair Irshad, Richard Cheng, Kurt Keutzer, Masayoshi Tomizuka, Quan Vuong, Ken Goldberg",
          "venue": "Conference on Robot Learning (CoRL) 2024",
          "note": "Oral Presentation, Top 4.3%",
          "links": [
            {
              "label": "Paper",
              "href": "https://arxiv.org/pdf/2409.03403"
            },
            {
              "label": "arXiv",
              "href": "https://arxiv.org/abs/2409.03403"
            },
            {
              "label": "Website",
              "href": "https://rovi-aug.github.io/"
            },
            {
              "label": "Code",
              "href": "https://github.com/BerkeleyAutomation/rovi-aug"
            },
            {
              "label": "Summary",
              "href": "https://twitter.com/Chenfeng_X/status/1831731664810340419"
            }
          ]
        },
        {
          "id": "mirage",
          "shortTitle": "Mirage",
          "title": "Mirage: Cross-Embodiment Zero-Shot Policy Transfer with Cross-Painting",
          "authors": "Lawrence Yunliang Chen*, Kush Hari*, Karthik Dharmarajan*, Chenfeng Xu, Quan Vuong, Ken Goldberg",
          "venue": "Robotics: Science and Systems (RSS) 2024",
          "note": "",
          "links": [
            {
              "label": "Paper",
              "href": "https://www.roboticsproceedings.org/rss20/p069.pdf"
            },
            {
              "label": "arXiv",
              "href": "https://arxiv.org/abs/2402.19249"
            },
            {
              "label": "Website",
              "href": "https://robot-mirage.github.io/"
            },
            {
              "label": "Code",
              "href": "https://github.com/BerkeleyAutomation/mirage"
            },
            {
              "label": "Summary",
              "href": "https://twitter.com/Lawrence_Y_Chen/status/1763237997284405620"
            }
          ]
        }
      ],
      "demo": {
        "title": "Transferring a drawer pull",
        "fps": 30,
        "frames": 241,
        "targetStart": 120,
        "robot": "Franka Panda & UR5 with Robotiq 2F-85",
        "source": "Motion fitted to two drawer trials · illustrative camera positions",
        "model": "scene.glb",
        "camera": {
          "center": [
            0,
            0.225,
            0
          ],
          "halfWidth": 1.015,
          "halfHeight": 0.605,
          "yaw": 0.28,
          "elevation": 0.48
        }
      }
    },
    {
      "id": "surgical",
      "index": 4,
      "shortLabel": "Surgical robotics",
      "kicker": "04 / Surgical dexterity",
      "title": "Surgical Robotics",
      "summary": "The aim is to automate surgical subtasks that require precise coordination, such as passing a needle between instruments during suturing and inserting a vascular shunt.",
      "accent": "#5eead4",
      "papers": [
        {
          "id": "stitch",
          "shortTitle": "STITCH",
          "title": "STITCH: Augmented Dexterity for Suture Throws Including Thread Coordination and Handoffs",
          "authors": "Kush Hari*, Hansoul Kim*, Will Panitch, Kishore Srinivas, Vincent Schorp, Karthik Dharmarajan, Shreya Ganti, Tara Sadjadpour, Ken Goldberg",
          "venue": "International Symposium on Medical Robotics (ISMR) 2024",
          "note": "Best Paper Finalist",
          "links": [
            {
              "label": "Paper",
              "href": "https://ieeexplore.ieee.org/stamp/stamp.jsp?arnumber=10585751"
            },
            {
              "label": "arXiv",
              "href": "https://arxiv.org/abs/2404.05151"
            },
            {
              "label": "Website",
              "href": "https://sites.google.com/berkeley.edu/stitch"
            }
          ]
        },
        {
          "id": "orbit-surgical",
          "shortTitle": "ORBIT-Surgical",
          "title": "ORBIT-Surgical: An Open-Simulation Framework for Learning Surgical Augmented Dexterity",
          "authors": "Qinxi Yu*, Masoud Moghani*, Karthik Dharmarajan, Vincent Schorp, Will Panitch, Jingzhou Liu, Kush Hari, Huang Huang, Mayank Mittal, Ken Goldberg, Animesh Garg",
          "venue": "International Conference on Robotics and Automation (ICRA) 2024",
          "note": "",
          "links": [
            {
              "label": "Paper",
              "href": "https://ieeexplore.ieee.org/document/10611637"
            },
            {
              "label": "arXiv",
              "href": "https://arxiv.org/abs/2404.16027"
            },
            {
              "label": "Website",
              "href": "https://orbit-surgical.github.io/"
            },
            {
              "label": "Code",
              "href": "https://github.com/orbit-surgical/orbit-surgical"
            },
            {
              "label": "Summary",
              "href": "https://x.com/MasoudMoghani/status/1790939952278323434"
            }
          ]
        },
        {
          "id": "avsi",
          "shortTitle": "AVSI",
          "title": "Automating Vascular Shunt Insertion with the dVRK Surgical Robot",
          "authors": "Karthik Dharmarajan*, Will Panitch*, Muyan Jiang, Kishore Srinivas, Baiyu Shi, Yahav Avigal, Huang Huang, Thomas Low, Danyal Fer, Ken Goldberg",
          "venue": "International Conference on Robotics and Automation (ICRA) 2023",
          "note": "",
          "links": [
            {
              "label": "arXiv",
              "href": "https://arxiv.org/abs/2211.02293"
            },
            {
              "label": "Paper",
              "href": "https://ieeexplore.ieee.org/document/10160966"
            },
            {
              "label": "Website",
              "href": "https://sites.google.com/berkeley.edu/autolab-avsi"
            }
          ]
        }
      ],
      "demo": {
        "title": "Autonomous suturing",
        "fps": 12,
        "frames": 60,
        "robot": "Dual dVRK patient-side manipulators with needle drivers",
        "source": "Estimated needle handoff · 20× source footage",
        "model": "scene.glb",
        "camera": {
          "center": [
            0,
            0.132,
            -0.345
          ],
          "halfWidth": 0.71,
          "halfHeight": 0.51,
          "yaw": 0.92,
          "elevation": 0.384
        }
      }
    }
  ]
};
