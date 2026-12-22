Feature: The project panel
  Left of Clips and Edits, every project says what it is, where it is and whether friends have it; the
  editor searches, filters, sorts and sizes the panel, and the open project stays open across the tabs.

  Background:
    Given the mock shoot is on this computer

  Scenario: A project shows its title, its ID, its state and its dates
    Given an editor opens the studio
    When they open the "Clips" tab
    Then the panel shows "261218-armada" as "Armada"
    And the panel shows "261218-au" as "Aú"
    And the panel says "Edited" about "261218-armada"
    And the panel says "1 clip · 0 pieces · 2 versions · 1 cover" about "261218-armada"
    And the panel says "updated today" about "261218-armada"
    And the panel says "Filmed" about "261218-au"
    And the panel says nothing about sharing "261218-armada"

  Scenario: The panel says which projects friends already have
    Given 3 more projects with 1 versions and covers each
    And the Share list holds these videos
      | id | title    | status    | type  | project       | kind      |
      | a  | armada   | published | hook  | 261218-armada | video     |
      | b  | armada   | ready     | steps | 261218-armada | video     |
      | c  | move 0   | ready     | hook  | move-0        |           |
      | d  | move 1   | ready     | hook  | 261201-move-1 | thumbnail |
      | e  | move 2   | editing   | hook  | 261202-move-2 | video     |
    When an editor opens the desktop app
    And they open the "Clips" tab
    Then the panel says "Published" about "261218-armada"
    And the panel says "Shared" about "261200-move-0"
    And the panel says "Only a cover shared" about "261201-move-1"
    And the panel says "Not shared" about "261202-move-2"
    When they pick "Not shared" as the panel's "Sharing"
    Then the project list reads "261218-au, 261202-move-2, 261201-move-1"
    When they pick "Edited" as the panel's "State"
    Then the project list reads "261202-move-2, 261201-move-1"
    When they press "Clear"
    Then the project list holds 5 projects

  Scenario Outline: A project without a cover gets a picture of its own footage
    When an editor opens the <app>
    And they open the "Clips" tab
    Then the panel shows the picture "gold/261218-armada/armada-hook-cover-v1.jpg" for "261218-armada"
    And the panel shows the picture "silver/previews/261218-au--filmed.jpg" for "261218-au"
    And the store holds the picture "silver/previews/261218-au--filmed.jpg"
    And no error is shown

    Examples:
      | app         |
      | studio      |
      | desktop app |

  Scenario: A project whose footage can't be read keeps its letter and says why
    Given the clip "bronze/261218-au/IMG_9003.MOV" is damaged
    And an editor opens the studio
    When they open the "Clips" tab
    Then the page shows "No picture: IMG_9003.MOV can't be read as a video"

  Scenario Outline: The panel sorts the projects
    Given 2 more projects with 3 versions and covers each
    And an editor opens the studio
    When they open the "Clips" tab
    And they pick "<order>" as the panel's "Sort by"
    Then the project list reads "<projects>"
    When they reload the page
    Then the project list reads "<projects>"

    Examples:
      | order         | projects                                                |
      | Newest shoot  | 261218-armada, 261218-au, 261201-move-1, 261200-move-0  |
      | Oldest shoot  | 261200-move-0, 261201-move-1, 261218-armada, 261218-au  |
      | Last updated  | 261201-move-1, 261200-move-0, 261218-au, 261218-armada  |
      | Name, A to Z  | 261218-armada, 261218-au, 261200-move-0, 261201-move-1  |
      | Most versions | 261201-move-1, 261200-move-0, 261218-armada, 261218-au  |

  Scenario: Typing finds a project, Enter opens it, and new results don't interrupt
    Given an editor opens the studio
    When they open the "Edits" tab
    And they look for "arm" in the panel
    Then the project list reads "261218-armada"
    When "gold/261218-armada/armada-hook-v3.mp4" appears in the store
    Then the versions of "261218-armada" are "armada-hook-v3.mp4, armada-hook-v2.mp4, armada-hook-v1.mp4"
    And the panel's search still holds "arm" and the focus
    When they press Enter in the panel's search
    Then the address is "#edits-261218-armada"

  Scenario: The panel's edge sizes it, and the size is kept
    Given an editor opens the studio
    When they open the "Clips" tab
    Then the panel is 300 pixels wide
    When they drag the panel's edge by 150 pixels
    Then the panel is 450 pixels wide
    When they press "ArrowRight" on the panel's edge
    Then the panel is 470 pixels wide
    When they reload the page
    Then the panel is 470 pixels wide
    When they press "Home" on the panel's edge
    Then the panel is 200 pixels wide
    When they double-click the panel's edge
    Then the panel is 300 pixels wide

  Scenario: A project opened by its link is in view in the panel
    Given 30 more projects with 1 versions and covers each
    And an editor opens the studio
    When they go to the address "#clips-261200-move-0"
    Then the panel has "261200-move-0" in view

  Scenario Outline: The open project stays open through a tab that has no projects
    Given an editor opens the studio
    When they go through "Clips, project 261218-armada, <tab>, Edits"
    Then the address is "#edits-261218-armada"

    Examples:
      | tab    |
      | Ingest |
      | Share  |
      | Jobs   |
