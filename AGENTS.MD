# AGENTS.md — SmartCBT Project Instructions

## 1. Project Overview

We are developing **SmartCBT**, a modern Computer-Based Testing (CBT), Continuous Assessment (CA), and Result Management System designed primarily for universities and polytechnics.

The system must support:

- Online examinations through web browsers.
- Offline examinations over a campus Local Area Network (LAN).
- A Windows desktop application.
- Student registration and management.
- Lecturer and administrator management.
- Subject and course management.
- Question bank creation and bulk question import.
- Examination scheduling and management.
- Automatic grading of objective CBT examinations.
- Continuous assessment management.
- Result computation and reporting.
- Excel and PDF result exports.
- Examination monitoring and interruption recovery.

The application must use one shared codebase and a unified backend/database architecture for web, desktop, online, and offline deployments.

## 2. Important Development Instructions

Follow these rules throughout development:

1. Work on one small task or module at a time.
2. Do not generate the entire application in one operation.
3. Inspect the existing project files before making changes.
4. Never overwrite existing working code without inspecting it first.
5. Explain the task and files you intend to modify before implementing it.
6. Implement only the approved task.
7. Run appropriate tests after implementation.
8. Fix errors before moving to another task.
9. Report the files changed, tests performed, and any outstanding issues.
10. Wait for my approval before proceeding to the next task.
11. Do not introduce major architectural changes or unrequested features.
12. Use clean, modular, maintainable code.
13. Implement important security and validation rules on the backend, not only in the frontend.
14. Do not claim that a feature works unless it has been implemented and tested.
15. Preserve existing functionality when adding new features.

I am developing this project step by step. Give clear explanations and avoid making several unrelated changes at once.

## 3. Technology Stack

Use the following proposed technologies, checking compatibility and installed versions before implementation.

### Backend
- Python 3.13
- Django
- Django REST Framework
- Django Channels where real-time communication is required.

### Frontend
- React
- TypeScript
- Tailwind CSS

### Database
- PostgreSQL

### Desktop Application
- Tauri
- Windows desktop installer.

### Other Technologies
- Redis and Celery where background processing is necessary.
- OpenPyXL for Excel generation and processing.
- A suitable Python PDF library for PDF reports.
- WebSockets or equivalent mechanisms for examination monitoring and heartbeat communication.
- Docker for deployment where appropriate.

Use a modular monolithic architecture initially. Do not introduce microservices unnecessarily.

## 4. Application Deployment Architecture

SmartCBT must support three deployment environments:

### A. Cloud/Online Deployment
- The application is hosted on a cloud server.
- Students and lecturers access it through a browser.
- Authentication and database operations are handled by the central backend.

### B. Campus LAN/Offline Deployment
- The institution can install the application on a local campus server.
- Students and lecturers connect through the institution's local network.
- Examinations must continue working without an internet connection.
- Student examination answers must be saved to the local campus server.
- The local server should be protected by a UPS or suitable backup power system.

### C. Windows Desktop Application
- Provide a Windows desktop application using Tauri.
- The desktop application must connect to the same backend services used by the web application.
- Do not create a separate database for the desktop application.
- The desktop client must support the appropriate online or campus LAN deployment.

The architecture should make it possible to deploy the same application to a cloud server or a campus-local server without maintaining separate versions of the system.

## 5. User Roles and Permissions

There must be only two administrative user roles:

### ADMIN

The administrator manages the institution-wide configuration and system operations.

Responsibilities include:

- Institution profile and settings.
- Institution logo and school/faculty branding.
- Creating and managing lecturer accounts.
- Department management.
- Academic sessions and semesters.
- Viewing and managing institution student records.
- Viewing subjects and examinations.
- Monitoring examination activities.
- Viewing and managing results according to permissions.
- Generating institution reports.
- System settings and backups.
- Security and audit management.

### LECTURER / INSTRUCTOR

Lecturers manage their assigned subjects and academic activities.

Responsibilities include:

- Creating and managing subjects.
- Registering students for subjects.
- Importing students through Excel.
- Managing question banks.
- Creating and configuring examinations.
- Activating and disabling examinations.
- Configuring examination duration.
- Selecting eligible students.
- Monitoring ongoing examinations.
- Entering attendance scores.
- Entering assignment scores.
- Entering test scores where required.
- Viewing examination results.
- Managing result visibility.
- Generating Excel and PDF reports.

### Students

Students are examination candidates, not administrative user roles.

They must not be assigned ADMIN or LECTURER permissions.

Students should be able to:

- Authenticate using their assigned examination credentials.
- View examinations available to them.
- Read examination instructions.
- Start examinations.
- Answer questions.
- Navigate between questions.
- Flag questions for review.
- Review their selected answers before submission.
- Submit examinations.
- View their scores only when the lecturer permits immediate score visibility or subsequently releases results.

Do not introduce additional administrative roles such as Examination Officer, Invigilator, HOD, or Student Administrator without my approval.

Examination monitoring and invigilation functions should be provided through authorized administrator and lecturer permissions.

## 6. Institution and Academic Management

The application must support institution-level academic information.

The ADMIN should be able to manage:

- Institution name.
- Institution logo.
- Faculty or school information.
- Departments.
- Academic sessions.
- Semesters.
- Academic levels.
- Lecturer accounts.

Support the following academic levels:

- 100 Level
- 200 Level
- 300 Level
- 400 Level
- 500 Level

Ensure institution-level data isolation. Users must not access records belonging to another institution.

## 7. Subject/Course Management

Lecturers must be able to create subjects.

When creating a subject, provide the following fields:

- Subject title.
- Subject code.
- Department.
- Academic level.
- Academic session.
- Semester.
- Optional subject description.

The department should be selected from departments created by the ADMIN.

The lecturer must select the appropriate academic level from 100 to 500.

Every subject must be linked to:

- The institution.
- The lecturer responsible for it.
- The department.
- Academic level.
- Academic session.
- Semester.

Lecturers should only access and manage subjects assigned to or created by them, subject to authorized administrator permissions.

## 8. Student Registration and Management

Lecturers must be able to register students for their subjects.

Student information should include:

- Full name.
- Matriculation number.
- Department.
- Academic level.
- Programme, where applicable.
- Academic session.
- Institution.
- Campus, where applicable.

### Excel Student Import

Provide a downloadable Excel template for student registration.

The template should contain the required student fields, including:

- Student full name.
- Matriculation number.
- Academic level.

Additional academic fields can be included where necessary.

The lecturer should be able to:

1. Download the Excel template.
2. Populate it with student information.
3. Upload the completed file.
4. Preview the imported records.
5. See valid and invalid records.
6. Identify missing fields and duplicate matriculation numbers.
7. Correct errors before confirming the import.
8. Confirm or cancel the import.

The system must validate:

- Required fields.
- Academic levels.
- Duplicate matriculation numbers.
- Invalid or missing data.
- Records belonging to the wrong institution or subject.

Imports must be transactional. Do not partially import records when an import fails.

Provide an error report that can be downloaded.

### Student Record Management

Lecturers should be able to:

- Search for individual students.
- View student records.
- Select individual students.
- Select multiple students.
- Select all students.
- Delete individual student records.
- Perform bulk deletion.

Use soft deletion or archiving when historical examination attempts or results depend on a student record. Never destroy historical examination records unintentionally.

## 9. Question Bank Management

Lecturers must be able to create and manage objective questions for their subjects.

Initial supported question types:

1. Multiple Choice Questions (MCQ).
2. True/False.
3. Multiple Select.

Each question should support:

- Question text.
- Question type.
- Answer options where applicable.
- Correct answer or answers.
- Marks.
- Subject.
- Optional topic.
- Optional difficulty level.
- Optional question image.

### Question Creation

Lecturers should be able to create questions individually through a form.

### Bulk Question Import

Support two import methods:

1. Upload a `.txt` file.
2. Copy and paste multiple questions into a text area.

Both methods must use the same question parsing and validation logic.

Use this example format:

QUESTION 1:
What does CPU stand for?

A. Central Processing Unit
B. Computer Personal Unit
C. Central Program Utility
D. Control Processing Unit

ANSWER: A
MARK: 2

QUESTION 2:
Which of these is an operating system?

A. Microsoft Word
B. Windows
C. Google Chrome
D. HTML

ANSWER: B
MARK: 2

### Question Import Requirements

The parser should detect:

- Question numbers.
- Question text.
- Answer options.
- Correct answers.
- Marks.

Before importing, display a preview showing:

- Total detected questions.
- Valid questions.
- Invalid questions.
- Missing answer options.
- Missing correct answers.
- Missing marks.
- Duplicate questions, where detectable.

Allow lecturers to edit or correct questions before confirming import.

Validate file types and sizes. Sanitize input and use database transactions.

### Question Management

Lecturers should be able to:

- Search questions.
- Filter questions.
- Preview individual questions.
- Edit questions.
- Select multiple questions.
- Select all questions.
- Delete individual questions.
- Perform bulk deletion.

Questions already referenced by examination attempts must be archived or protected from destructive deletion.

## 10. Examination Management and Configuration

Lecturers must be able to create and configure examinations for their subjects.

Each examination should support:

- Examination title.
- Subject title and code.
- Department.
- Academic level.
- Academic session.
- Semester.
- Examination date.
- Start time.
- End time.
- Examination duration.
- Total marks.
- Number of questions.
- Examination instructions.
- Eligible students.
- Question selection.
- Question randomization.
- Answer-option randomization.
- Maximum attempts, where applicable.
- Examination access credentials or assigned candidate access.

### Examination Duration

The lecturer must be able to configure the examination duration.

Duration should be configurable in minutes or hours.

The server must enforce the configured duration. Do not rely exclusively on a JavaScript countdown timer.

### Examination Activation and Deactivation

The lecturer must have controls to:

- Create an examination in draft mode.
- Preview the examination.
- Activate or publish the examination.
- Disable or deactivate an examination.
- Reactivate an examination when appropriate.

Only an active and eligible examination should be accessible to students.

The system must prevent access to:

- Draft examinations.
- Unpublished examinations.
- Disabled examinations.
- Expired examinations.
- Examinations outside their permitted availability window.

When an examination is disabled, students must not be able to start new attempts.

If an examination is disabled while attempts are in progress, handle the situation safely. Preserve student answers and existing attempt records. Do not silently delete or corrupt ongoing or submitted attempts.

Record examination activation, deactivation, and related administrative actions in the audit log.

### Examination Question Selection

Lecturers must be able to select questions from the question bank for a particular examination.

Support:

- Individual question selection.
- Multiple question selection.
- Selecting all eligible questions.
- Configuring the total marks.
- Configuring question randomization.
- Configuring answer-option randomization.

Validate the examination configuration before publishing it.

## 11. Student CBT Examination Interface

The examination interface must be modern, clear, responsive, and easy to use.

Students should be able to:

- Log in using their examination credentials.
- View available examinations.
- Read examination instructions.
- Start an eligible examination.
- View questions.
- Select answers.
- Move to the next question.
- Return to previous questions.
- Navigate directly to a question.
- Flag questions for later review.
- See answered and unanswered question indicators.
- View remaining examination time.
- Review all selected answers before submission.
- Submit their examination.

### Answer Saving

Save answers automatically as students work.

Use reliable backend persistence so that answers are not lost when:

- The browser closes unexpectedly.
- The internet connection is interrupted.
- The student refreshes the page.
- The computer loses power.
- The student temporarily disconnects from the campus network.

The system must prevent duplicate submissions and unauthorized answer modification.

### Review Answers Before Submission

Students must have an opportunity to review their selections before final submission.

Provide a dedicated **Review Answers** screen.

The review screen must:

- Display all examination questions.
- Show the answer selected for each question.
- Clearly identify answered questions.
- Clearly identify unanswered questions.
- Identify questions flagged for review.
- Allow students to return to any question.
- Allow students to change their selected answers before final submission.

Before final submission, display a confirmation screen or dialog.

The confirmation must clearly indicate:

- The number of questions answered.
- The number of unanswered questions.
- The number of flagged questions.
- A warning if unanswered questions remain.

Students must be able to return to the examination instead of submitting immediately.

Once the student confirms final submission:

- Submit the examination.
- Save the final answers.
- Lock the attempt.
- Prevent further answer modification.
- Begin automatic grading.

Do not allow a student to bypass the review and final submission controls through unauthorized requests.

## 12. Examination Timer, Interruption and Recovery

This is a critical feature.

The examination timer must be controlled by the server rather than relying solely on the student's device clock.

The timer must stop counting when:

- Electricity or computer power goes off.
- The network connection is lost.
- The student logs out.
- The student is disconnected from the examination session.

The timer must remain paused until the student authenticates and explicitly resumes the examination.

### Timer Architecture

Maintain server-side examination state, including:

- Allocated examination duration.
- Accumulated active time.
- Last valid heartbeat.
- Remaining time.
- Attempt status.
- Pause timestamp.
- Resume timestamp.
- Interruption count.

Implement a heartbeat mechanism between the student application and backend.

If the heartbeat is not received within a configurable timeout or grace period, the server should safely mark the examination session as interrupted and pause the timer.

When the student reconnects:

1. Require authentication.
2. Recover the existing examination attempt.
3. Restore saved answers.
4. Restore remaining examination time.
5. Require an explicit resume action.
6. Continue from the saved state.

Do not automatically restart the examination from the beginning.

Do not automatically treat every interruption as examination malpractice.

### Power Failure and Server Recovery

If the campus server itself loses power, it may not know the exact moment of the interruption.

Persist the last confirmed active examination time and answers.

After a server restart:

- Recover the examination state.
- Restore saved answers.
- Restore the last safely persisted timer state.
- Prevent duplicate submissions.
- Record the recovery event.

Recommend a UPS or suitable backup power system for the campus server.

## 13. Automatic Examination Grading

All objective CBT examination answers must be automatically graded.

There must be no manual marking of objective examination answers.

The grading engine must support:

- MCQ grading.
- True/False grading.
- Multiple-select grading.

The system must:

- Compare student answers with the correct answers.
- Calculate marks per question.
- Calculate the examination score.
- Calculate the total score.
- Apply the configured marking rules.
- Prevent duplicate grading.
- Ensure grading is idempotent.
- Protect examination scores from unauthorized modification.

For multiple-select questions, implement a clearly defined scoring rule and apply it consistently.

Once an examination is submitted and graded, the result must be stored securely.

## 14. Examination Result Visibility

The lecturer must be able to decide whether students can see their examination scores immediately after submission.

This must be a configurable setting for each examination.

Provide two options when creating or editing an examination:

### Option A: Show Score Immediately

When enabled:

- The student submits the examination.
- The system automatically grades the objective answers.
- The student sees their examination score on the screen after successful submission.
- Display the score only after grading is completed.

### Option B: Hide Score After Submission

When enabled:

- The student submits the examination.
- The system automatically grades and saves the answers.
- The student sees a successful submission confirmation.
- The examination score is not displayed.
- The lecturer can release or publish the result later through the result management process.

### Security Requirements

- The setting must be stored against the individual examination.
- The backend must enforce the visibility setting.
- Students must not be able to retrieve hidden scores through API requests.
- Do not rely only on hiding score elements in the frontend.
- Changing result visibility must not modify the actual examination score.
- Record important result release and visibility changes in the audit log.

The examination timer must stop when the student submits, regardless of the score visibility setting.

## 15. Examination Monitoring

Lecturers and authorized administrators should be able to monitor examination activities.

Provide relevant information such as:

- Examination title.
- Number of registered candidates.
- Number of students who started.
- Number of students currently active.
- Number of students who submitted.
- Number of students who have not started.
- Interrupted examination sessions.
- Submission status.

Record relevant examination events, including:

- Login.
- Examination start.
- Answer saving.
- Pause.
- Resume.
- Network interruption.
- Logout.
- Final submission.
- Automatic grading.
- Examination recovery.

Monitoring must not unnecessarily expose sensitive student information to unauthorized users.

## 16. Continuous Assessment Management

The system must support continuous assessment activities alongside CBT examinations.

Lecturers should be able to enter:

- Attendance scores.
- Assignment scores.
- Test scores.
- Practical scores, where applicable.

The system must allow multiple assignments or tests where the institution requires them.

Each assessment component should support:

- Assessment title.
- Maximum obtainable score.
- Student score.
- Assessment date, where applicable.

Validate that entered scores do not exceed the maximum obtainable marks.

Record who entered or modified each score and when the change occurred.

**Important:** Attendance, assignment, test, and practical scores may be entered manually by lecturers. Objective CBT examination answers must be automatically graded.

## 17. Result Computation and Management

The system must combine continuous assessment and examination scores.

Support configurable assessment weights.

Example:

- Attendance: 5 marks.
- Assignment: 10 marks.
- Test: 15 marks.
- Examination: 70 marks.
- Total: 100 marks.

Do not hardcode these values. Allow authorized lecturers or administrators to configure the applicable assessment structure.

Calculate:

- Total student score.
- Grade.
- Pass or fail status.
- Highest score.
- Lowest score.
- Class average.
- Pass percentage.
- Failure percentage.

Support configurable grading scales.

Protect published and historical results from unauthorized changes. Maintain audit records of score modifications and result releases.

## 18. Excel Result Export

Lecturers must be able to generate a complete course result in **one Excel worksheet**.

Use OpenPyXL.

The result worksheet must contain a professional institutional heading.

### Result Header

Include:

- Institution logo.
- School or faculty logo, where available.
- Institution name.
- Faculty or school name.
- Department name.
- Course title.
- Course code.
- Lecturer/instructor name.
- Examination date and time.
- Academic level.
- Academic session.
- Semester.
- Total registered students.
- Number present.
- Number absent.

### Result Columns

Include:

1. S/N.
2. Student full name.
3. Matriculation number.
4. Academic level.
5. Attendance score.
6. Assignment score.
7. Test score.
8. Practical score, where applicable.
9. Examination score.
10. Total score.
11. Grade.
12. Remarks.

### Excel Formatting

The generated workbook should have:

- One worksheet for the course result.
- Professional formatting.
- Appropriate column widths.
- Clear headings.
- Borders.
- Consistent alignment.
- Appropriate number formatting.
- Formulas where appropriate.
- Summary statistics.
- Print-friendly page setup.
- Institution branding.

Do not split a course result across multiple worksheets unless I explicitly request it.

## 19. PDF Result Export

Allow lecturers to export course results as PDF.

PDF reports should contain the same essential institutional information and result columns as the Excel report.

Ensure:

- Professional layout.
- Institution branding.
- Readable fonts.
- Appropriate page orientation.
- Proper page breaks.
- Clear result tables.

## 20. Authentication and Security

Security is a core requirement.

Implement:

- Secure authentication.
- Strong password hashing.
- Role-based access control.
- Institution-level data isolation.
- Backend permission checks.
- Secure sessions.
- CSRF protection where applicable.
- Input validation.
- SQL injection protection.
- XSS protection.
- Secure file upload validation.
- Audit logging.
- Backup and recovery mechanisms.
- Examination attempt protection.
- Secure result handling.

Never expose passwords, API secrets, database credentials, or other sensitive configuration values in frontend code or public repositories.

Never disable security controls simply to make a feature work.

All sensitive operations must be authorized and validated on the backend.

## 21. User Interface and Experience

Build a modern, professional, responsive interface.

The application should be suitable for universities and polytechnics.

### ADMIN Dashboard

Include:

- Institution overview.
- Lecturer management.
- Department management.
- Academic session management.
- Subject overview.
- Student records.
- Examination monitoring.
- Results and reports.
- System settings.

### LECTURER Dashboard

Include:

- My subjects.
- Create subject.
- Student management.
- Excel student import.
- Question bank.
- TXT question import.
- Examination creation.
- Examination configuration.
- Examination activation and deactivation.
- Examination monitoring.
- Continuous assessment entry.
- Result management.
- Excel and PDF exports.

### Student Examination Interface

Prioritize:

- Clear question presentation.
- Easy answer selection.
- Question navigation.
- Answered/unanswered indicators.
- Flagged questions.
- Visible remaining time.
- Review Answers screen.
- Final submission confirmation.
- Clear submission feedback.

The examination interface must remain usable on typical student computers and supported browsers.

## 22. Testing Requirements

Test each module before moving to the next.

Testing must include:

- Authentication and role permissions.
- Subject creation.
- Department and level validation.
- Student registration.
- Excel import and validation.
- Question creation.
- TXT question parsing.
- Question import validation.
- Examination creation.
- Examination activation and deactivation.
- Examination duration enforcement.
- Student eligibility.
- Question randomization.
- Answer saving.
- Question navigation.
- Answer review before submission.
- Final submission confirmation.
- Automatic grading.
- Immediate score visibility.
- Hidden score protection.
- Timer pause and resume.
- Network interruption recovery.
- Power interruption recovery.
- Duplicate submission prevention.
- Continuous assessment calculations.
- Result computation.
- Excel export.
- PDF export.
- Institution-level data isolation.
- Concurrent student examination sessions.

Do not move to the next module while critical errors remain unresolved.

## 23. Development Phases

Follow this development sequence.

### Phase 1: Project Foundation
- Inspect the development environment.
- Verify installed software and versions.
- Set up the Django backend.
- Set up the React frontend.
- Configure PostgreSQL.
- Establish project structure.
- Configure environment variables.
- Test frontend/backend communication.

### Phase 2: Authentication and Institution Management
- Implement authentication.
- Implement ADMIN and LECTURER roles.
- Implement institution settings.
- Implement department management.
- Implement lecturer management.
- Implement academic sessions and semesters.

### Phase 3: Subject and Student Management
- Implement subject creation.
- Implement department and academic-level selection.
- Implement student registration.
- Generate Excel student templates.
- Implement Excel student imports.
- Implement student search and selection.
- Implement individual and bulk deletion with historical record protection.

### Phase 4: Question Bank
- Implement individual question creation.
- Implement question editing and management.
- Implement TXT question upload.
- Implement copy-and-paste question import.
- Implement parsing and validation.
- Implement question preview and correction.
- Implement question selection and deletion.

### Phase 5: Examination Management
- Implement examination creation.
- Implement examination scheduling.
- Implement duration configuration.
- Implement eligible student selection.
- Implement question selection.
- Implement question and option randomization.
- Implement examination activation and deactivation.
- Implement immediate score visibility settings.
- Implement examination preview and validation.

### Phase 6: CBT Examination Engine
- Implement candidate authentication.
- Implement examination instructions.
- Implement question display.
- Implement answer selection and navigation.
- Implement automatic answer saving.
- Implement question flagging.
- Implement the Review Answers screen.
- Implement final submission confirmation.
- Implement server-controlled examination timer.
- Implement heartbeat and interruption detection.
- Implement pause and resume.
- Implement recovery after disconnection.
- Implement automatic objective grading.
- Implement result visibility enforcement.
- Implement duplicate submission prevention.

### Phase 7: Assessment and Results
- Implement attendance entry.
- Implement assignment entry.
- Implement test and practical score entry.
- Implement assessment weighting.
- Implement result calculations.
- Implement grading scales.
- Implement Excel result export.
- Implement PDF result export.
- Implement result visibility and release management.

### Phase 8: Desktop and Offline Deployment
- Integrate Tauri.
- Build the Windows desktop application.
- Configure campus-local server deployment.
- Test LAN access.
- Test offline examinations.
- Test power interruption recovery.
- Test backups and restoration.

### Phase 9: Security and Production Readiness
- Review authentication and permissions.
- Review institution-level isolation.
- Review examination security.
- Test concurrent examination sessions.
- Test network and power interruption scenarios.
- Test result integrity.
- Test performance.
- Prepare production deployment documentation.

## 24. Final Development Rules

Always remember:

- Students are candidates, not administrative user roles.
- There are only two administrative roles: ADMIN and LECTURER.
- Lecturers create subjects and configure examinations.
- Lecturers control examination duration, activation, and deactivation.
- Students can review their answers before final submission.
- Students must receive a clear warning about unanswered questions before submitting.
- Objective CBT examinations are automatically graded.
- No manual marking of objective examination answers.
- Lecturers can manually enter attendance, assignment, test, and practical scores where applicable.
- Lecturers decide whether students see their scores immediately after submission.
- Hidden scores must remain inaccessible through backend APIs until authorized release.
- Examination timers must pause on disconnection, power interruption, or logout and resume only after authentication and explicit student action.
- Answers and examination progress must be preserved during interruptions.
- Excel course results must be generated in one worksheet.
- The web application, desktop application, and offline LAN deployment must use the same application architecture and backend rules.
- Security, data integrity, and examination reliability must never be sacrificed for convenience.

**IMPORTANT: Do not start implementing the entire project at once. Begin by inspecting the existing project and environment. Report what you find, identify the next appropriate small task, and wait for my approval before implementing it.**