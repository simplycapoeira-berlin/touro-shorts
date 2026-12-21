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
    And the wall shows "queixada fail, armada hook, au steps"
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

  Scenario Outline: The kind chips tell videos from thumbnails
    Given the Share list holds these videos
      | id    | title        | status | kind      | thumb  | file                  |
      | cover | armada cover | ready  | thumbnail | abc123 | armada-cover-v1.jpg   |
    When a friend opens the shared link
    And they filter by "<chip>"
    Then the chip "<chip>" counts <n>
    And the wall shows <n> card(s)
    And the card "armada cover" <link>

    Examples:
      | chip       | n | link                                 |
      | All        | 4 | downloads "armada-cover-v1.jpg"      |
      | Thumbnails | 1 | downloads "armada-cover-v1.jpg"      |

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
    Then the card "au steps" has no "Download" link
    And the card "armada hook" links "Download" to "https://drive.google.com/a"
    And the card "queixada fail" links "Open post" to "https://instagram.com/p/q"
    And the card "queixada fail" shows "▶ 12.5k"

  Scenario: The headline numbers add up
    When a friend opens the shared link
    Then the numbers say "3 in gold, 2 ready to go, 1 published"

  Scenario: On the editing computer the wall lists the versions and thumbnails in gold
    Given the mock shoot is on this computer
    And an editor opens the studio
    When they open the "Share" tab
    Then the wall shows "armada-hook-cover-v1.jpg, armada-hook-v1.mp4, armada-hook-v2.mp4"
    And the card "armada-hook-cover-v1.jpg" shows "Thumbnail"

  Scenario: Every poster says whether it is a video or a thumbnail
    Given the Share list holds these videos
      | id    | title        | status | kind      | thumb  |
      | cover | armada cover | ready  | thumbnail | abc123 |
    When a friend opens the shared link
    Then the poster of "armada cover" says "▣ Thumbnail"
    And the poster of "armada hook" says "▶ Video"
