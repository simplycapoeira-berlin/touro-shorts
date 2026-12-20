Feature: Chatting with Claude
  Claude is simulated: it answers with a line that names a render.

  Background:
    Given the mock shoot is on this computer
    And an editor opens the studio

  Scenario Outline: A message gets an answer, and a named render plays in the chat
    When they send "<message>" by <how>
    Then the chat shows "<message>"
    And the chat shows "Here it is"
    And the chat plays "gold/261218-armada/armada-hook-v2.mp4"

    Examples:
      | message                   | how          |
      | make the armada hook      | pressing Send |
      | render the next version   | pressing Enter |

  Scenario: An empty message is not sent
    When they send "   " by pressing Send
    Then Claude was asked 0 time(s)

  Scenario Outline: A suggestion asks Claude in one press
    When they open the "<tab>" tab
    And they press the suggestion "<chip>"
    Then Claude was asked 1 time(s)
    And the chat shows "<asked>"

    Examples:
      | tab   | chip             | asked                                     |
      | Ingest | Annotate only   | Annotate the new clips in bronze/inbox/   |
      | Clips  | Where are we?   | Give me a one-line status of every project |
      | Jobs   | What happened?  | Summarise the last jobs in the history    |

  Scenario: A second message waits for the first answer
    Given Claude answers slowly
    When they send "first" by pressing Send
    And they send "second" by pressing Enter
    Then Claude was asked 1 time(s)

  Scenario: When Claude can't be started the chat says why
    Given Claude can't be started
    When they send "make the armada hook" by pressing Send
    Then the chat shows "Chat failed"
    And the chat shows "claude is not installed"
    And the error says "The chat with Claude failed"

  Scenario: Talking fills the message box where Claude can take dictation
    Given Claude can take dictation and hears "make the armada hook"
    When an editor opens the desktop app
    And they press the mic
    Then the message box holds "make the armada hook"
    When they press the mic
    Then the mic is "shown"

  Scenario: The mic hides and says why when the editor says no
    Given Claude can take dictation, but the editor says no
    When an editor opens the desktop app
    And they press the mic
    Then the mic is "hidden"
    And the error says "The mic is off for this app. Type instead, or use the Mac's own dictation (press Fn twice)."

  Scenario: Without dictation the installed app shows no mic that can't listen
    When an editor opens the desktop app
    Then the mic is "hidden"

  Scenario: When Claude is signed out, one press signs it in
    Given Claude is signed out on this computer
    When they send "make the armada hook" by pressing Send
    Then the chat shows "Claude isn't signed in on this computer."
    When they press "Sign in to Claude"
    Then the chat shows "Signed in. Send your message again."
    And Claude was signed in 1 time(s)

  Scenario: The installed app signs Claude in too
    Given Claude is signed out on this computer
    When an editor opens the desktop app
    And they send "make the armada hook" by pressing Send
    And they press "Sign in to Claude"
    Then the chat shows "Signed in. Send your message again."
    And Claude was signed in 1 time(s)
