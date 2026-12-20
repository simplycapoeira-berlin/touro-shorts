Feature: Every button and link does what it says
  One scenario per clickable control not covered by its stage's feature: what the person presses,
  and what they then see (or what Claude is asked).

  Background:
    Given the mock shoot is on this computer

  Scenario: Projectify asks Claude to group the inbox and wait
    Given an editor opens the studio
    When they press "Projectify 1 clip(s)"
    Then Claude was asked "Projectify the inbox"
    And Claude was asked "run `touro-shorts sort` only after I say OK"

  Scenario: "What is this?" asks Claude about one clip
    Given an editor opens the studio
    When they press "What is this?" on "IMG_9001.MOV"
    Then Claude was asked "What is in bronze/inbox/IMG_9001.MOV?"

  Scenario: A shoot's review button opens its review page
    Given an editor opens the studio
    When they start "261218 review ↗"
    Then the status says "Opening the review page in your browser (previews can take a minute)…"
    And the review page opened for "silver/annotations/261218.json"

  Scenario: Change shows and hides the store folder form
    Given an editor opens the studio
    Then the store folder form is hidden
    When they press "Change"
    Then the store folder form is shown
    When they press "Change"
    Then the store folder form is hidden

  Scenario: Find it again says why when there is no store to find
    Given an editor opens the studio
    When they press "Find it again"
    Then the error says "Looking for the store in your Drive didn't work"
    And the error says "no store, or folder with bronze/ and gold/, in it"

  Scenario: A project card opens the project's clips
    Given an editor opens the studio
    When they open the "Clips" tab
    And they open the project card "261218-armada"
    Then the address is "#clips-261218-armada"
    And the heading says "261218-armada: 2 segment(s), 0 cut in silver"

  Scenario: "Annotate this" asks Claude to annotate one raw clip
    Given an editor opens the studio
    When they open the project "261218-armada"
    And they press "Annotate this" on "IMG_9002.MOV"
    Then Claude was asked "Annotate bronze/261218-armada/IMG_9002.MOV for 261218-armada"

  Scenario Outline: The project list narrows Edits to one project, and All projects widens it again
    Given an editor opens the studio
    When they open the "Edits" tab
    And they open "<project>" in the project list
    Then the address is "#edits-<project>"
    And the Edits page shows the projects "<project>"
    When they open "All projects" in the project list
    Then the address is "#edits"
    And the Edits page shows the projects "261218-armada"

    Examples:
      | project       |
      | 261218-armada |
      | 261218-au     |

  Scenario: The project list puts the newest shoot first, by the date in each name
    Given 2 more projects with 1 versions and covers each
    And an editor opens the studio
    Then the project list reads "261218-armada, 261218-au, 261201-move-1, 261200-move-0"

  Scenario: A project's title in Edits opens that project alone
    Given 1 more projects with 2 versions and covers each
    And an editor opens the studio
    When they open the "Edits" tab
    Then the Edits page shows the projects "261218-armada, 261200-move-0"
    When they open "261200-move-0" by its title
    Then the Edits page shows the projects "261200-move-0"

  Scenario: Removing a cover needs a second press
    Given an editor opens the studio
    When they open the "Edits" tab
    And they press "Remove" on "armada-hook-cover-v1.jpg"
    And they press "Press again to remove" on "armada-hook-cover-v1.jpg"
    Then the page does not show "armada-hook-cover-v1.jpg"

  Scenario: Share with friends on the editing computer checks the version is in gold
    Given an editor opens the studio
    When they open the "Edits" tab
    And they press "Share with friends" on "armada-hook-v2.mp4"
    Then the status says "gold: 261218-armada + armada-hook-v2.mp4 (video)"

  Scenario Outline: In the desktop app a video loads when its Play button is pressed
    When an editor opens the desktop app
    And they open the "<tab>" tab
    And they press "▶ Play" on "<video>"
    Then "<video>" plays in place

    Examples:
      | tab    | video              |
      | Edits  | armada-hook-v1.mp4 |
      | Ingest | IMG_9001.MOV       |

  Scenario: In the desktop app a segment plays from a small copy of its raw clip
    When an editor opens the desktop app
    And they open the project "261218-armada"
    And they press "▶ Play" on segment 1
    Then segment 1 plays in place
    And the store holds a preview of "IMG_9002"

  Scenario: A clip that can't be read says why in red, never nothing
    Given the clip "bronze/261218-armada/IMG_9002.MOV" is not on this computer
    When an editor opens the desktop app
    And they open the project "261218-armada"
    And they press "▶ Play" on segment 1
    Then segment 1 says "Can't play IMG_9002.MOV here"
    And segment 1 says "isn't in the store on this computer"
    And segment 1 offers "Try again"

  Scenario: Shift+Enter starts a new line instead of sending
    Given an editor opens the studio
    When they type "first line", Shift+Enter and "second line" in the message box
    Then the message box holds the lines "first line" and "second line"
    And Claude was asked 0 time(s)
