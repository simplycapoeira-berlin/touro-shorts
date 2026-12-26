Feature: Share, the friends' wall (gold)
  Friends open the wall's own link: no editing computer, only the gold videos, read-only. The app's own
  link (it needs the computer, so it can't be shared) shows the same wall and offers the editor app.

  Background:
    Given the Share list holds these videos
      | id        | title           | status    | type  | shot       | drive                         | url                              | views |
      | armada    | armada hook     | ready     | hook  | 2026-12-18 | https://drive.google.com/a    |                                  | 0     |
      | au        | au steps        | scheduled | steps | 2026-12-08 | javascript:alert(1)           |                                  | 0     |
      | queixada  | queixada fail   | published | fail  | 2026-12-01 | https://drive.google.com/q    | https://instagram.com/p/q        | 12500 |
      | draft     | ginga draft     | idea      | other | 2026-11-24 |                               |                                  | 0     |

  Scenario: A friend sees only Share and no editing buttons
    When a friend opens the shared link
    Then there are no stage tabs
    And the wall shows "Queixada fail, Armada hook, Au steps"
    And no card has a "Mark published" button

  Scenario Outline: "Edit on this computer" always answers, also when the app is installed already
    Given the Claude desktop app says the editor is "<state>", and installing answers "<answer>"
    When someone opens the app's link in a browser
    And they press "Edit on this computer"
    Then the page asked to "request"
    And the status says "<says>"

    Examples:
      | state     | answer    | says                                                                                   |
      | available | installed | The editor app is installed: open Touro Shorts from your Applications or the Dock.     |
      | available | cancelled | Edit on this computer                                                                  |

  Scenario: An install that fails says so in red
    Given the Claude desktop app says the editor is "available", and installing answers "failed"
    When someone opens the app's link in a browser
    And they press "Edit on this computer"
    Then the error says "The install didn't work"
    And the error says "Try Install as app in this page's menu in the Claude desktop app."

  Scenario: An installed editor opens from the button when the desktop app can open it
    Given the Claude desktop app says the editor is "installed", and installing answers "installed"
    And the Claude desktop app can open the installed editor
    When someone opens the app's link in a browser
    And they press "Open the editor app"
    Then the page asked to "open"

  Scenario: An installed editor the desktop app can't open says where to find it
    Given the Claude desktop app says the editor is "installed", and installing answers "installed"
    When someone opens the app's link in a browser
    Then the status says "The editor app is installed: open Touro Shorts from your Applications or the Dock."

  Scenario Outline: The filter chips count and filter by status
    When a friend opens the shared link
    And they filter by "<chip>"
    Then the chip "<chip>" counts <n>
    And the wall shows <n> card(s)

    Examples:
      | chip          | n |
      | All           | 3 |
      | Ready to post | 1 |
      | Scheduled     | 1 |
      | Published     | 1 |

  Scenario: A project is one card, and its pop-up downloads its videos and thumbnails
    Given the Share list holds these videos
      | id    | title                 | status    | kind      | project          | file                | thumb  | drive                      |
      | video | Aú batido, steps      | published | video     | 261208-au-batido | au-batido-v2.mp4    | abc123 | https://drive.google.com/b |
      | hook  | Aú batido             | published | video     | 261208-au-batido | au-hook-v1.mp4      | abc124 | https://drive.google.com/h |
      | cover | au batido thumbnail 1 | ready     | thumbnail | 261208-au-batido | au-hook-cover-v1.jpg | abc125 |                            |
    When a friend opens the shared link
    Then the wall shows "Queixada fail, Armada hook, Au steps, Aú batido"
    And the card "Aú batido" shows "2 videos · 1 thumbnail"
    And the card "Aú batido" shows the picture "abc125"
    And the chip "Published" counts 2
    When they open the card "Aú batido"
    Then the pop-up shows 2 videos and 1 thumbnail(s)
    And in the pop-up "Aú batido, steps" links "Download" to "https://drive.google.com/b"
    And in the pop-up "Aú batido" links "Download" to "https://drive.google.com/h"
    And in the pop-up "au batido thumbnail 1" downloads "au-hook-cover-v1.jpg"
    When they press "Close" in the pop-up
    Then the pop-up is gone

  Scenario Outline: A pop-up shows the video and its thumbnail side by side, also on a phone
    Given the Share list holds these videos
      | id    | title       | status | kind      | project       |
      | video | raiz        | ready  | video     | 261215-raiz   |
      | cover | raiz cover  | ready  | thumbnail | 261215-raiz   |
    And the screen is <width> pixels wide
    When a friend opens the shared link
    And they open the card "Raiz"
    Then in the pop-up "raiz" and "raiz cover" are side by side

    Examples:
      | width |
      | 360   |
      | 390   |
      | 1400  |

  Scenario Outline: A project's card shows the thumbnail chosen for it, else the one named like it
    Given the Share list holds these videos
      | id    | title                | status | kind      | project           | thumb | front   |
      | own   | Five steps thumbnail | ready  | thumbnail | 261120-five-steps | own1  |         |
      | other | Aú sem mão thumbnail | ready  | thumbnail | 261120-five-steps | aus1  | <front> |
    When a friend opens the shared link
    Then the card "Five steps" shows the picture "<shown>"

    Examples:
      | front | shown |
      | yes   | aus1  |
      |       | own1  |

  Scenario Outline: A project is found by any of its entries, and named as they write it
    Given the Share list holds these videos
      | id    | title               | move         | status | kind      | project             | thumb |
      | steps | Pisão rodado, steps | Pisão rodado | ready  | video     | 261215-pisao-rodado | vid1  |
      | cover | winter cover        |              | ready  | thumbnail | 261215-pisao-rodado |       |
    When a friend opens the shared link
    And they search for "<q>"
    Then the wall shows "Pisão rodado"
    And the card "Pisão rodado" shows the picture "vid1"

    Examples:
      | q      |
      | winter |
      | pisao  |

  Scenario Outline: Search finds videos by any word, in any case
    When a friend opens the shared link
    And they search for "<q>"
    Then the wall shows <n> card(s)

    Examples:
      | q        | n |
      | ARMADA   | 1 |
      | steps    | 1 |
      | nothing  | 0 |

  Scenario: Only safe links are offered
    When a friend opens the shared link
    Then the card "Queixada fail" shows "▶ 12.5k"
    When they open the card "Au steps"
    Then the pop-up says "No file to download yet"
    When they press "Close" in the pop-up
    And they open the card "Armada hook"
    Then in the pop-up "armada hook" links "Download" to "https://drive.google.com/a"
    When they press "Close" in the pop-up
    And they open the card "Queixada fail"
    Then in the pop-up "queixada fail" links "Open post" to "https://instagram.com/p/q"

  Scenario: The headline numbers add up
    When a friend opens the shared link
    Then the numbers say "3 projects, 2 ready to go, 1 published"

  Scenario: On the editing computer the wall lists the versions and thumbnails in gold
    Given the mock shoot is on this computer
    And an editor opens the studio
    When they open the "Share" tab
    Then the wall shows "armada-hook-cover-v1.jpg, armada-hook-v1.mp4, armada-hook-v2.mp4"
    And the card "armada-hook-cover-v1.jpg" shows "Thumbnail"

  Scenario Outline: An editor's posters and chips tell videos from thumbnails
    Given the mock shoot is on this computer
    And the Share list holds these videos
      | id    | title        | status | kind      | thumb  | file                |
      | cover | armada cover | ready  | thumbnail | abc123 | armada-cover-v1.jpg |
    When an editor opens the desktop app
    And they open the "Share" tab
    Then the poster of "armada cover" says "▣ Thumbnail"
    And the poster of "armada hook" says "▶ Video"
    When they filter by "<chip>"
    Then the chip "<chip>" counts <n>
    And the wall shows <n> card(s)
    And the card "armada cover" downloads "armada-cover-v1.jpg"

    Examples:
      | chip       | n |
      | All        | 4 |
      | Thumbnails | 1 |
