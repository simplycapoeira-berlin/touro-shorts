Feature: The installed desktop app
  The same page inside the Claude desktop app, with the repo found on disk and the shared database.

  Background:
    Given the mock shoot is on this computer
    And the Share list holds these videos
      | id     | title      | status | type | shot       | drive | url | views |
      | au     | au steps   | ready  | steps | 2026-12-08 |      |     | 0     |

  Scenario: The app finds the repo in the home folder by itself
    When an editor opens the desktop app
    Then the page is "ingest"
    And the inbox shows "IMG_9001.MOV"

  Scenario: Sharing a version with friends adds it to the wall with a frame of the video as its poster
    When an editor opens the desktop app
    And they open the "Edits" tab
    And they press "Share with friends" on "armada-hook-v2.mp4"
    And they open the "Share" tab
    Then the wall shows "Armada, Au steps"
    And the video "261218-armada--armada-hook" is "ready" at "v2" with a cover
    And the video "261218-armada--armada-hook" has the poster "armada-hook-v2.jpg"
    And the card "Armada" shows its poster

  Scenario: Edits marks the versions that are shared with friends
    When an editor opens the desktop app
    And they open the "Edits" tab
    And they press "Share with friends" on "armada-hook-v1.mp4"
    Then "armada-hook-v1.mp4" is tagged "Shared"
    When they press "Share with friends" on "armada-hook-v2.mp4"
    Then "armada-hook-v2.mp4" is tagged "Shared"
    And "armada-hook-v1.mp4" is not tagged "Shared"
    And "armada-hook-cover-v1.jpg" is not tagged "Shared"

  Scenario: Sharing a newer version moves the same video to it
    When an editor opens the desktop app
    And they open the "Edits" tab
    And they press "Share with friends" on "armada-hook-v1.mp4"
    And they press "Share with friends" on "armada-hook-v2.mp4"
    Then the Share list holds 2 video(s)
    And the video "261218-armada--armada-hook" is "ready" at "v2" with a cover
    And the video "261218-armada--armada-hook" has the poster "armada-hook-v2.jpg"

  Scenario Outline: Another edit of a project is a video of its own, beside the published one
    Given the Share list holds these videos
      | id   | title      | status    | type | shot       | project       | file   | views |
      | five | Five steps | published | hook | 2026-12-18 | 261218-armada | <file> | 0     |
    When an editor opens the desktop app
    And they open the "Edits" tab
    And they press "Share with friends" on "armada-hook-v2.mp4"
    Then the Share list holds <n> video(s)
    And the video "five" has "file" "<five>"
    And the video "five" has "status" "published"
    And the video "<shared>" has "title" "<title>"
    And the video "<shared>" has "status" "<status>"

    Examples:
      | file               | n | five               | shared                     | title      | status    |
      | 261218-hook-v1.mp4 | 3 | 261218-hook-v1.mp4 | 261218-armada--armada-hook | armada     | ready     |
      | armada-hook-v1.mp4 | 2 | armada-hook-v2.mp4 | five                       | Five steps | published |

  Scenario: Download opens the shared video's own file in Drive, never the whole gold folder
    Given Google Drive knows "armada-hook-v1.mp4" as "1qho_ULDl_iwDF0_kcvJQeHtqVF7guzIZ"
    When an editor opens the desktop app
    And they open the "Edits" tab
    And they press "Share with friends" on "armada-hook-v1.mp4"
    Then the video "261218-armada--armada-hook" has "drive" "https://drive.google.com/file/d/1qho_ULDl_iwDF0_kcvJQeHtqVF7guzIZ/view"
    When they open the "Share" tab
    And they open the card "Armada"
    Then in the pop-up "armada" links "Download" to "https://drive.google.com/file/d/1qho_ULDl_iwDF0_kcvJQeHtqVF7guzIZ/view"
    When they press "Close" in the pop-up
    And they open the card "Au steps"
    Then in the pop-up "au steps" has no "Download"
    When they press "Close" in the pop-up
    And they open the "Edits" tab
    And they press "Share with friends" on "armada-hook-v2.mp4"
    Then the video "261218-armada--armada-hook" has no Drive link, so it never opens v1

  Scenario Outline: A shared video starts with what the project says about it
    When an editor opens the desktop app
    And they open the "Edits" tab
    And they press "Share with friends" on "armada-hook-v1.mp4"
    Then the video "261218-armada--armada-hook" has "<field>" "<value>"

    Examples:
      | field   | value                      |
      | title   | armada                     |
      | type    | hook                       |
      | shot    | 2026-12-18                 |
      | project | 261218-armada              |
      | file    | armada-hook-v1.mp4         |
      | layer   | gold                       |
      | kind    | video                      |

  Scenario: Sharing a cover adds a thumbnail that downloads as the picture itself
    When an editor opens the desktop app
    And they open the "Edits" tab
    And they press "Share with friends" on "armada-hook-cover-v1.jpg"
    Then the video "261218-armada--armada-hook-cover-v1" has "kind" "thumbnail"
    And the video "261218-armada--armada-hook-cover-v1" is "ready" at "v1" with a cover
    When they open the "Share" tab
    Then the card "Armada" shows "1 thumbnail"
    When they open the card "Armada"
    Then in the pop-up "armada hook thumbnail v1" downloads "armada-hook-cover-v1.jpg"

  Scenario Outline: An editor marks a video published or edits it
    When an editor opens the desktop app
    And they open the "Share" tab
    And they open the card "Au steps"
    And they <act> "au steps"
    Then the video "au" has "<field>" "<value>"

    Examples:
      | act                         | field  | value     |
      | press Mark published on     | status | published |
      | set the views to 300 on     | views  | 300       |
      | set the status to Scheduled on | status | scheduled |

  Scenario: Unsharing takes a video off the Share list after a second press
    When an editor opens the desktop app
    And they open the "Share" tab
    And they open the card "Au steps"
    And in the pop-up they press "Unshare" for "au steps"
    Then the Share list holds 1 video(s)
    When in the pop-up they press "Press again to unshare" for "au steps"
    Then the Share list holds 0 video(s)
    And the pop-up is gone

  Scenario: Each video of a project is published and unshared alone, with the pop-up open
    Given the Share list holds these videos
      | id    | title       | status | kind      | project     | shot       |
      | steps | raiz steps  | ready  | video     | 261215-raiz | 2026-12-15 |
      | hook  | raiz hook   | ready  | video     | 261215-raiz | 2026-12-15 |
      | cover | raiz cover  | ready  | thumbnail | 261215-raiz | 2026-12-15 |
    When an editor opens the desktop app
    And they open the "Share" tab
    Then the wall shows "Raiz, Au steps"
    And the card "Raiz" shows "2 videos · 1 thumbnail"
    When they open the card "Raiz"
    And they press Mark published on "raiz steps"
    Then in the pop-up "raiz steps" says "Published"
    And in the pop-up "raiz steps" has no "Mark published"
    And the video "hook" has "status" "ready"
    And the chip "Published" counts 0
    When they press Mark published on "raiz hook"
    Then the chip "Published" counts 1
    When in the pop-up they press "Unshare" for "raiz cover"
    And in the pop-up they press "Press again to unshare" for "raiz cover"
    Then the Share list holds 3 video(s)
    And the pop-up is open for "Raiz"

  Scenario: A change that can't be saved says so in the pop-up, and can be tried again
    Given the Share list can't be written
    When an editor opens the desktop app
    And they open the "Share" tab
    And they open the card "Au steps"
    And they press Mark published on "au steps"
    Then the pop-up says "Couldn't save au steps"
    And the pop-up says "no permission to write"
    And in the pop-up "au steps" says "Mark published"

  Scenario: The Share tab links to the friends' wall
    When an editor opens the desktop app
    And they open the "Share" tab
    Then the page links "Open the friends' wall" to the wall

  Scenario: A clip dropped in the desktop app lands in the inbox
    When an editor opens the desktop app
    And they drop the files "IMG_9600.MOV" on the page
    Then the inbox shows "IMG_9001.MOV, IMG_9600.MOV"

  Scenario Outline: The desktop app refuses what the inbox can't take
    When an editor opens the desktop app
    And they drop the files "<file>" on the page
    Then the error says "1 of 1 file(s) didn't go into the inbox"
    And the error says "<why>"

    Examples:
      | file         | why                                     |
      | notes.txt    | only .m4v/.mov/.mp4 clips               |
      | IMG_9001.MOV | bronze/inbox/IMG_9001.MOV is already in the inbox |

  Scenario: A project opens with the keyboard, and Cancel in Edit changes nothing
    When an editor opens the desktop app
    And they open the "Share" tab
    And they open the card "Au steps" with the keyboard
    Then the pop-up is open for "Au steps"
    When in the pop-up they press "Edit" for "au steps"
    Then the dialog for "au steps" is open
    When they cancel the dialog
    Then the pop-up is open for "Au steps"
    And the video "au" has "status" "ready"
