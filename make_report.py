from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak
from reportlab.lib import colors
import os

SS = "/home/neel/assignment7/screenshots/"
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name='Body', fontSize=11, leading=16, spaceAfter=10))

doc = SimpleDocTemplate("/home/neel/assignment7/report.pdf", pagesize=A4,
                         topMargin=0.7*inch, bottomMargin=0.7*inch)
story = []

def h1(text):
    story.append(Paragraph(text, styles['Heading1']))
    story.append(Spacer(1, 8))

def h2(text):
    story.append(Paragraph(text, styles['Heading2']))
    story.append(Spacer(1, 6))

def p(text):
    story.append(Paragraph(text, styles['Body']))

def img(filename, caption):
    path = os.path.join(SS, filename)
    if os.path.exists(path):
        story.append(Image(path, width=5*inch, height=3*inch))
        story.append(Paragraph(f"<i>{caption}</i>", styles['Normal']))
        story.append(Spacer(1, 12))

story.append(Paragraph("Assignment 7: Secure Network Application Development Using TCP", styles['Title']))
story.append(Spacer(1, 20))

h1("1. Objective")
p("To enhance the GUI-based multi-client TCP chat application (Assignment 6) by implementing "
  "authentication, secure password storage, duplicate login prevention, input validation, "
  "failed-login protection, and session management, while verifying communication using Wireshark.")

h1("2. Security Features Implemented")
p("<b>Authentication:</b> Username/password check before granting chat access.")
p("<b>Secure Password Storage:</b> Passwords hashed using SHA-256 (hashlib.sha256), never stored or logged in plaintext.")
p("<b>Duplicate Login Prevention:</b> Server tracks active usernames in memory and rejects a second login for an already-connected user.")
p("<b>Input Validation:</b> Username length (3-20 chars), non-empty password, message size limit (500 chars), unsupported command rejection.")
p("<b>Failed Login Protection:</b> Account blocked for 60 seconds after 5 consecutive failed attempts.")
p("<b>Session Management:</b> Manual logout (/logout) and automatic timeout after 5 minutes of inactivity.")
p("<b>Secure Logging:</b> All security events (LOGIN, FAILED_LOGIN, BLOCKED, DUPLICATE_LOGIN, LOGOUT) logged with timestamp, event, username, and IP. Passwords are never logged.")

h1("3. System Architecture")
p("<b>server.py:</b> Multi-threaded TCP server using socket and threading, one thread per client. "
  "Maintains an in-memory clients dictionary for active sessions, failed_attempts and blocked_users "
  "dictionaries for login protection, and a background thread for session-timeout checks.")
p("<b>client_gui.py:</b> Tkinter-based GUI client. Connects via TCP socket, handles login prompts, "
  "displays chat in a scrolled text widget, and sends messages and commands.")
p("<b>users.csv:</b> Stores username and password_hash pairs.")
p("<b>chat_history.csv / security_log.txt:</b> Persistent logs for messages and security events.")

h1("4. Implementation")
p("Passwords are hashed with SHA-256 before comparison using hashlib.sha256(password.encode()).hexdigest(). "
  "Duplicate logins are prevented by checking the in-memory clients dictionary for an existing session with "
  "the same username before allowing a new login. Failed attempts are tracked per-username and the account "
  "is blocked for 60 seconds after 5 failures. Session timeout is enforced by a background thread comparing "
  "last_active timestamps every 30 seconds against a 300-second threshold.")

story.append(PageBreak())
h1("5. Testing")
data = [
    ["Test Case", "Result"],
    ["Valid login (ClientA/pass123)", "Success - AUTH_SUCCESS returned"],
    ["Duplicate login (ClientA while active)", "Rejected - User already logged in"],
    ["5 wrong passwords (ClientC)", "Blocked for 60 seconds"],
    ["Broadcast message", "Delivered to all connected clients"],
    ["Private message (/msg)", "Delivered only to target user"],
    ["Logout (/logout)", "Session closed, other clients notified"],
    ["Oversized message (>500 chars)", "Rejected with error"],
]
t = Table(data, colWidths=[3*inch, 2.8*inch])
t.setStyle(TableStyle([
    ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#333333")),
    ('TEXTCOLOR', (0,0), (-1,0), colors.white),
    ('GRID', (0,0), (-1,-1), 0.5, colors.grey),
    ('FONTSIZE', (0,0), (-1,-1), 9),
    ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#f0f0f0")]),
]))
story.append(t)
story.append(Spacer(1, 20))

h2("Screenshot Evidence")
img("login_success.png", "Figure 1: Successful login")
img("duplicate_login.png", "Figure 2: Duplicate login rejected")
img("failed_login_block.png", "Figure 3: Account blocked after 5 failed attempts")
img("private_message.png", "Figure 4: Private message exchange")
img("logout.png", "Figure 5: Logout confirmation")
img("security_log.png", "Figure 6: security_log.txt contents")

story.append(PageBreak())
h1("6. Wireshark Verification")
p("Traffic was captured on the loopback interface (lo) with filter tcp.port == 5000. "
  "The capture confirms the TCP handshake, login sequence, chat message exchange, and "
  "connection teardown on logout. As this is an application-level exercise without TLS, "
  "credentials are visible at the packet level within the local test environment; this is "
  "noted as a limitation and a candidate for future improvement (e.g. wrapping with TLS/SSL).")
img("wireshark_login.png", "Figure 7: Wireshark capture showing login/chat traffic on tcp.port 5000")

h1("7. Conclusion")
p("The application now implements practical, application-layer security controls: authentication, "
  "hashed password storage, duplicate-session prevention, input validation, brute-force protection, "
  "and session lifecycle management, meeting all assignment requirements while keeping the existing "
  "GUI and networking structure from Assignment 6 intact.")

doc.build(story)
print("report.pdf created successfully!")
