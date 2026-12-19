Feature: Edits, every version of every edit (gold)

  Background:
    Given the mock shoot is on this computer
    And an editor opens the studio
    And they open the "Edits" tab

  Scenario: Versions are listed newest first
    Then the versions of "261218-armada" are "armada-hook-v2.mp4, armada-hook-v1.mp4"

  Scenario Outline: Putting one version in gold tags only that version
    When they press "Put in gold" on "<render>"
    Then "<render>" is tagged "in gold"
    And "<other>" is not tagged "in gold"
    And the gold layer holds "261218-armada/<render>, 261218-armada/armada-hook-cover-v1.jpg"

    Examples:
      | render             | other              |
      | armada-hook-v1.mp4 | armada-hook-v2.mp4 |
      | armada-hook-v2.mp4 | armada-hook-v1.mp4 |

  Scenario: Removing a version needs a second press
    When they press "Remove" on "armada-hook-v1.mp4"
    Then "armada-hook-v1.mp4" shows the button "Press again to remove"
    When they press "Press again to remove" on "armada-hook-v1.mp4"
    Then the versions of "261218-armada" are "armada-hook-v2.mp4"

  Scenario: A first press alone removes nothing
    When they press "Remove" on "armada-hook-v1.mp4"
    And they wait 3.2 seconds
    Then "armada-hook-v1.mp4" shows the button "Remove"
    And the versions of "261218-armada" are "armada-hook-v2.mp4, armada-hook-v1.mp4"

  Scenario: Copying every version to gold
    When they press "Copy every version to gold"
    Then "armada-hook-v1.mp4" is tagged "in gold"
    And "armada-hook-v2.mp4" is tagged "in gold"

  Scenario: Feedback starts a message about the version
    When they press "Feedback…" on "armada-hook-v2.mp4"
    Then the message box holds "About projects/261218-armada/out/armada-hook-v2.mp4: "

  Scenario: Every version says it is a video, every cover that it is a thumbnail
    Then "armada-hook-v2.mp4" is marked as a video
    And "armada-hook-cover-v1.jpg" is marked as a thumbnail

  Scenario: An alternative thumbnail goes to gold alone
    When they press "Put in gold" on "armada-hook-cover-v1.jpg"
    Then "armada-hook-cover-v1.jpg" is tagged "in gold"
    And "armada-hook-v2.mp4" is not tagged "in gold"
    And the status says "gold: 261218-armada + armada-hook-cover-v1.jpg (thumbnail)"
    And the gold layer holds "261218-armada/armada-hook-cover-v1.jpg"
