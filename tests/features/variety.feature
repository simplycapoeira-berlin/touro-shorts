Feature: The same features with more varied data and screens
  Phones, small app windows and wide screens; a big shoot; many clips at once; filters with search.

  Scenario Outline: Every screen width switches tabs and never scrolls sideways
    Given the mock shoot is on this computer
    And 6 more projects with 3 versions and covers each
    And the screen is <width> pixels wide
    And an editor opens the studio
    When they go through "Edits, Clips, project 261218-armada, Edits, Share, Jobs, Ingest"
    And they press Back 1 time(s)
    Then the page is "jobs"
    And the page never scrolls sideways on "<way>"

    Examples:
      | width | way                                            |
      | 390   | Ingest, Clips, project 261218-armada, Edits, Share, Jobs |
      | 720   | Ingest, Clips, project 261218-armada, Edits, Share, Jobs |
      | 1400  | Ingest, Clips, project 261218-armada, Edits, Share, Jobs |

  Scenario Outline: A friend's wall fits every screen
    Given the Share list holds these videos
      | id       | title         | status    | type  | shot       | drive                      | url | views  |
      | armada   | armada hook   | ready     | hook  | 2026-12-18 | https://drive.google.com/a |     | 0      |
      | queixada | queixada fail | published | fail  | 2026-12-01 |                            |     | 125000 |
    And the screen is <width> pixels wide
    When a friend opens the shared link
    Then the wall shows "Armada hook, Queixada fail"
    And the page never scrolls sideways on "Share"

    Examples:
      | width |
      | 390   |
      | 720   |
      | 1400  |

  Scenario: A big shoot lists every project, newest first, and every version
    Given the mock shoot is on this computer
    And 14 more projects with 4 versions and covers each
    And an editor opens the studio
    When they open the "Clips" tab
    Then the project list starts with "261218-armada, 261218-au, 261213-move-13"
    And the project list holds 16 projects
    When they open the "Edits" tab
    Then the Edits page shows 15 projects with 58 versions

  Scenario: Ten clips dropped at once all land in the inbox
    Given the mock shoot is on this computer
    And an editor opens the studio
    When they drop the files "A1.MOV, A2.MOV, A3.MOV, A4.MOV, A5.MOV, A6.MOV, A7.MOV, A8.MOV, A9.MOV, A10.MOV" on the page
    Then the inbox shows "IMG_9001.MOV, A1.MOV, A2.MOV, A3.MOV, A4.MOV, A5.MOV, A6.MOV, A7.MOV, A8.MOV, A9.MOV, A10.MOV"
    And the status says "10 clip(s) added to the inbox."

  Scenario Outline: Filters and search together
    Given the Share list holds these videos
      | id        | title          | status    | type  | shot       | drive | url | views |
      | armada    | armada hook    | ready     | hook  | 2026-12-18 |       |     | 0     |
      | armada2   | armada steps   | published | steps | 2026-12-18 |       |     | 0     |
      | au        | au steps       | scheduled | steps | 2026-12-08 |       |     | 0     |
      | queixada  | queixada fail  | published | fail  | 2026-12-01 |       |     | 0     |
    When a friend opens the shared link
    And they filter by "<chip>"
    And they search for "<q>"
    Then the wall shows <n> card(s)
    When they filter by "All"
    Then the wall shows <all> card(s)

    Examples:
      | chip          | q      | n | all |
      | Published     | armada | 1 | 2   |
      | Published     | steps  | 1 | 2   |
      | Ready to post | steps  | 0 | 2   |
      | Scheduled     | au     | 1 | 1   |
      | All           | STEPS  | 2 | 2   |

  Scenario: A video marked published moves to Published
    Given the mock shoot is on this computer
    And the Share list holds these videos
      | id | title    | status | type  | shot       | drive | url | views |
      | au | au steps | ready  | steps | 2026-12-08 |       |     | 0     |
    When an editor opens the desktop app
    And they open the "Share" tab
    And they open the card "Au steps"
    And they press Mark published on "au steps"
    Then the chip "Published" counts 1
    And the chip "Ready to post" counts 0
    And in the pop-up "au steps" says "Out "
