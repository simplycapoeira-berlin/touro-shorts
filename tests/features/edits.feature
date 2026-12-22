Feature: Edits, every version of every edit (gold)

  Background:
    Given the mock shoot is on this computer
    And an editor opens the studio
    And they open the "Edits" tab

  Scenario: Versions are listed newest first
    Then the versions of "261218-armada" are "armada-hook-v2.mp4, armada-hook-v1.mp4"

  Scenario: Every render and cover is in gold as soon as it is made
    Then the gold layer holds "261218-armada/armada-hook-v1.mp4, 261218-armada/armada-hook-v2.mp4, 261218-armada/armada-hook-cover-v1.jpg"
    And the page does not show "Put in gold"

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

  Scenario: Feedback copies the version's path to start a message with
    When they press "Feedback…" on "armada-hook-v2.mp4"
    Then the request copied for Claude says "About gold/261218-armada/armada-hook-v2.mp4: "

  Scenario: Every version says it is a video, every cover that it is a thumbnail
    Then "armada-hook-v2.mp4" is marked as a video
    And "armada-hook-cover-v1.jpg" is marked as a thumbnail

  Scenario: An alternative thumbnail can be shared on its own
    When they press "Share with friends" on "armada-hook-cover-v1.jpg"
    Then the status says "gold: 261218-armada + armada-hook-cover-v1.jpg (thumbnail)"
