Feature: New results show by themselves
  Whoever makes a result (Claude in the chat, a step, another account through Drive), the open app
  sees the store change and shows it, without a reload and without cutting off what the editor watches.

  Background:
    Given the mock shoot is on this computer
    And an editor opens the studio

  Scenario: A render made while Edits is open joins its versions
    When they open the "Edits" tab
    And "gold/261218-armada/armada-hook-v3.mp4" appears in the store
    Then the versions of "261218-armada" are "armada-hook-v3.mp4, armada-hook-v2.mp4, armada-hook-v1.mp4"
    And no error is shown

  Scenario: A clip another account put in the inbox shows in Ingest
    When they open the "Ingest" tab
    And "bronze/inbox/IMG_9009.MOV" appears in the store
    Then the work area lists "IMG_9001.MOV, IMG_9009.MOV"

  Scenario: A render Claude names before it is made waits in the chat, then plays there
    Given Claude names "gold/261218-armada/armada-hook-v3.mp4" before making it
    When they send "make the next version" by pressing Send
    Then the chat shows "armada-hook-v3.mp4 isn't made yet: it plays here once it's in gold."
    And no error is shown
    When "gold/261218-armada/armada-hook-v3.mp4" appears in the store
    Then the chat plays "gold/261218-armada/armada-hook-v3.mp4"

  Scenario: A video being watched isn't cut off: a button offers what's new
    When they open the "Edits" tab
    And they play "armada-hook-v2.mp4"
    And "gold/261218-armada/armada-hook-v3.mp4" appears in the store
    Then the status says "New results are in: show them"
    And the versions of "261218-armada" are "armada-hook-v2.mp4, armada-hook-v1.mp4"
    When they press "New results are in: show them"
    Then the versions of "261218-armada" are "armada-hook-v3.mp4, armada-hook-v2.mp4, armada-hook-v1.mp4"

  Scenario: The installed app shows new results too
    When an editor opens the desktop app
    And they open the "Edits" tab
    And "gold/261218-armada/armada-hook-v3.mp4" appears in the store
    Then the versions of "261218-armada" are "armada-hook-v3.mp4, armada-hook-v2.mp4, armada-hook-v1.mp4"

  Scenario: A shoot that Drive syncs in clip by clip doesn't make the page read the store for each
    When they open the "Ingest" tab
    And Drive syncs 20 clips into the inbox, one every 0.25 seconds
    Then the work area lists "IMG_9600.MOV, IMG_9619.MOV"
    And the page read the store at most 4 times

  Scenario: A big Edits page loads only the versions in view
    Given 40 more projects with 20 versions and covers each
    When they open the "Edits" tab
    Then the work area lists "move-0-hook-v20.mp4, move-39-hook-v1.mp4"
    And the page asked for at most 60 files
