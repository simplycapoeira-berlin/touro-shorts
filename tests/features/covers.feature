Feature: Picking the frame of a cover
  A user finds the moment themselves, frame by frame, and gets the cover made from exactly that frame.

  Background:
    Given the mock shoot is on this computer
    And "261218-armada" has the edit of its hook

  Scenario Outline: The frame a user picks becomes a new cover
    Given an editor opens the <app>
    When they open the project "261218-armada"
    And they press "Pick a cover frame"
    Then the frame picker shows "IMG_9002.MOV · 0.70 s"
    When they press "Frame ›"
    And they press "Frame ›"
    Then the frame picker shows "IMG_9002.MOV · 0.77 s"
    When they start "Make the cover"
    Then the frame picker says "armada-hook-cover-v2.jpg is in Edits"
    And the newest cover of "261218-armada" was made from "bronze/261218-armada/IMG_9002.MOV" at "0.767"

    Examples:
      | app         |
      | studio      |
      | desktop app |

  Scenario: The slider moves one frame per arrow key, and stays inside the clip
    Given an editor opens the studio
    When they open the project "261218-armada"
    And they press "Pick a cover frame"
    Then the frame picker shows "IMG_9002.MOV · 0.70 s"
    When they press the "ArrowLeft" key on the frame slider
    Then the frame picker shows "IMG_9002.MOV · 0.67 s"
    When they press the "End" key on the frame slider
    Then the frame picker shows "IMG_9002.MOV · 0.97 s"

  Scenario: Any other footage of the project can give the frame
    Given an editor opens the studio
    When they open the project "261218-armada"
    And they press "Pick a cover frame"
    And they pick the other footage "IMG_9002.MOV, the whole clip"
    Then the frame picker shows "IMG_9002.MOV · 0.00 s"
    When they press "Hook"
    Then the frame picker shows "IMG_9002.MOV · 0.10 s"

  Scenario: A cover in Edits opens the picker for its own video
    Given an editor opens the studio
    When they open the "Edits" tab
    And they press "Pick another frame" on "armada-hook-cover-v1.jpg"
    Then the frame picker shows "IMG_9002.MOV · 0.70 s"

  Scenario: A project without a video says what to do first
    Given an editor opens the studio
    When they open the project "261218-au"
    And they press "Pick a cover frame"
    Then the frame picker says "Ask Claude to make one first"

  Scenario: A clip that isn't on this computer says so in the picker
    Given the clip "bronze/261218-armada/IMG_9002.MOV" is not on this computer
    And an editor opens the desktop app
    When they open the project "261218-armada"
    And they press "Pick a cover frame"
    Then the frame picker says "Can't play IMG_9002.MOV here"
