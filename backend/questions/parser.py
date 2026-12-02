import re
from typing import List, Dict, Any, Tuple
from dataclasses import dataclass, field


@dataclass
class ParsedQuestion:
    question_text: str = ''
    question_type: str = ''
    options: Dict[str, str] = field(default_factory=dict)
    correct_answers: List[str] = field(default_factory=list)
    marks: float = None
    topic: str = ''
    difficulty: str = ''
    raw_block: str = ''
    block_number: int = 0


@dataclass
class ParseResult:
    questions: List[ParsedQuestion] = field(default_factory=list)
    errors: List[Dict[str, Any]] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


class QuestionParser:
    """
    Parser for TXT question format.
    Supports MCQ, TRUE_FALSE, and MULTIPLE_SELECT question types.
    """

    REQUIRED_FIELDS = ['QUESTION', 'TYPE', 'ANSWER', 'MARK']
    VALID_TYPES = ['MCQ', 'TRUE_FALSE', 'MULTIPLE_SELECT']
    VALID_DIFFICULTIES = ['EASY', 'MEDIUM', 'HARD']
    FIELD_MAPPING = {
        'QUESTION': 'question_text',
        'TYPE': 'question_type',
        'ANSWER': 'correct_answers',
        'MARK': 'marks',
    }

    def parse(self, content: str) -> ParseResult:
        """Parse TXT content and return ParseResult"""
        result = ParseResult()
        blocks = self._split_into_blocks(content)

        for block_num, block in enumerate(blocks, 1):
            if not block.strip():
                continue

            question, errors = self._parse_block(block, block_num)
            if question:
                result.questions.append(question)
            if errors:
                result.errors.extend(errors)

        return result

    def _split_into_blocks(self, content: str) -> List[str]:
        """Split content into question blocks separated by blank lines"""
        # Normalize line endings
        content = content.replace('\r\n', '\n').replace('\r', '\n')

        # Split by double newlines (blank lines)
        blocks = re.split(r'\n\s*\n', content)

        # Filter out empty blocks
        return [block.strip() for block in blocks if block.strip()]

    def _parse_block(self, block: str, block_num: int) -> Tuple[ParsedQuestion, List[Dict[str, Any]]]:
        """Parse a single question block"""
        question = ParsedQuestion(block_number=block_num, raw_block=block)
        errors = []

        lines = [line.strip() for line in block.split('\n') if line.strip()]

        if not lines:
            errors.append({
                'block': block_num,
                'field': 'block',
                'message': 'Empty question block'
            })
            return question, errors

        # Parse fields
        i = 0
        while i < len(lines):
            line = lines[i]

            # QUESTION
            if line.startswith('QUESTION'):
                question.question_text = self._extract_question_text(lines, i)
                i += 1
                # Skip content lines that are part of the question
                while i < len(lines) and not self._is_field_line(lines[i]):
                    if lines[i]:
                        question.question_text += ' ' + lines[i]
                    i += 1
                question.question_text = question.question_text.strip()
                continue

            # TYPE
            if line.startswith('TYPE:'):
                question.question_type = line.split(':', 1)[1].strip().upper()
                i += 1
                continue

            # ANSWER
            if line.startswith('ANSWER:'):
                answer_str = line.split(':', 1)[1].strip()
                question.correct_answers = [ans.strip().upper() for ans in answer_str.split(',') if ans.strip()]
                i += 1
                continue

            # MARK
            if line.startswith('MARK:'):
                mark_str = line.split(':', 1)[1].strip()
                try:
                    question.marks = float(mark_str)
                except ValueError:
                    errors.append({
                        'block': block_num,
                        'field': 'MARK',
                        'message': f'Invalid mark value: {mark_str}'
                    })
                i += 1
                continue

            # TOPIC
            if line.startswith('TOPIC:'):
                question.topic = line.split(':', 1)[1].strip()
                i += 1
                continue

            # DIFFICULTY
            if line.startswith('DIFFICULTY:'):
                question.difficulty = line.split(':', 1)[1].strip().upper()
                i += 1
                continue

            # Option lines (A., B., etc.)
            if self._is_option_line(line):
                option_match = re.match(r'^([A-Z])\.\s*(.+)$', line)
                if option_match:
                    option_key = option_match.group(1)
                    option_value = option_match.group(2).strip()
                    question.options[option_key] = option_value
                i += 1
                continue

            # Unknown line
            i += 1

        # Validate parsed question
        validation_errors = self._validate_question(question, errors)
        errors.extend(validation_errors)

        return question, errors

    def _is_field_line(self, line: str) -> bool:
        """Check if line is a field definition (TYPE:, ANSWER:, etc.)"""
        field_prefixes = ['TYPE:', 'ANSWER:', 'MARK:', 'TOPIC:', 'DIFFICULTY:']
        return any(line.startswith(prefix) for prefix in field_prefixes)

    def _is_option_line(self, line: str) -> bool:
        """Check if line is an option (A., B., etc.)"""
        return bool(re.match(r'^[A-Z]\.\s', line))

    def _extract_question_text(self, lines: List[str], start_idx: int) -> str:
        """Extract question text from QUESTION line"""
        line = lines[start_idx]
        # Remove "QUESTION N:" prefix
        match = re.match(r'QUESTION\s+\d+:\s*(.*)', line)
        if match:
            return match.group(1).strip()
        return ''

    def _validate_question(self, question: ParsedQuestion, existing_errors: List[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Validate a parsed question"""
        errors = []
        block_num = question.block_number

        # Check required fields
        # First check if there are already parsing errors for MARK
        all_errors = existing_errors or []
        has_mark_error = any(e.get('field') == 'MARK' for e in all_errors)
        for field_name in self.REQUIRED_FIELDS:
            attr_name = self.FIELD_MAPPING.get(field_name, field_name.lower().replace(' ', '_'))
            value = getattr(question, attr_name)
            if not value and field_name != 'QUESTION' and field_name != 'ANSWER':  # question_text and correct_answers handled separately
                if field_name == 'TYPE' and not question.question_type:
                    errors.append({
                        'block': block_num,
                        'field': field_name,
                        'message': f'Missing required field: {field_name}'
                    })
                elif field_name == 'MARK' and not has_mark_error and (question.marks is None or question.marks <= 0):
                    errors.append({
                        'block': block_num,
                        'field': field_name,
                        'message': f'Missing or invalid required field: {field_name}'
                    })

        # Validate question text
        if not question.question_text:
            errors.append({
                'block': block_num,
                'field': 'QUESTION',
                'message': 'Question text is required'
            })

        # Validate question type
        if question.question_type not in self.VALID_TYPES:
            errors.append({
                'block': block_num,
                'field': 'TYPE',
                'message': f'Invalid question type: {question.question_type}. Must be one of: {", ".join(self.VALID_TYPES)}'
            })
            return errors  # Don't continue validation if type is invalid

        # Type-specific validation
        if question.question_type == 'MCQ':
            errors.extend(self._validate_mcq(question))
        elif question.question_type == 'TRUE_FALSE':
            errors.extend(self._validate_true_false(question))
        elif question.question_type == 'MULTIPLE_SELECT':
            errors.extend(self._validate_multiple_select(question))

        # Validate marks
        # Only validate if no parsing error for MARK
        all_errors_combined = all_errors + errors
        has_mark_error = any(e.get('field') == 'MARK' for e in all_errors_combined)
        if not has_mark_error and (question.marks is None or question.marks <= 0):
            errors.append({
                'block': block_num,
                'field': 'MARK',
                'message': 'Marks must be greater than zero'
            })

        # Validate difficulty
        if question.difficulty and question.difficulty not in self.VALID_DIFFICULTIES:
            errors.append({
                'block': block_num,
                'field': 'DIFFICULTY',
                'message': f'Invalid difficulty: {question.difficulty}. Must be one of: {", ".join(self.VALID_DIFFICULTIES)}'
            })

        return errors

    def _validate_mcq(self, question: ParsedQuestion) -> List[Dict[str, Any]]:
        """Validate MCQ question"""
        errors = []
        block_num = question.block_number

        # Must have at least two options
        if len(question.options) < 2:
            errors.append({
                'block': block_num,
                'field': 'options',
                'message': 'MCQ must have at least two options'
            })

        # Exactly one correct answer
        if len(question.correct_answers) != 1:
            errors.append({
                'block': block_num,
                'field': 'ANSWER',
                'message': 'MCQ must have exactly one correct answer'
            })
        else:
            # Correct answer must exist in options
            correct = question.correct_answers[0]
            if correct not in question.options:
                errors.append({
                    'block': block_num,
                    'field': 'ANSWER',
                    'message': f'Correct answer "{correct}" not found in options'
                })

        return errors

    def _validate_true_false(self, question: ParsedQuestion) -> List[Dict[str, Any]]:
        """Validate True/False question"""
        errors = []
        block_num = question.block_number

        # Exactly one correct answer
        if len(question.correct_answers) != 1:
            errors.append({
                'block': block_num,
                'field': 'ANSWER',
                'message': 'True/False must have exactly one correct answer'
            })
        else:
            correct = question.correct_answers[0]
            if correct not in ['TRUE', 'FALSE']:
                errors.append({
                    'block': block_num,
                    'field': 'ANSWER',
                    'message': f'True/False answer must be TRUE or FALSE, got: {correct}'
                })

        return errors

    def _validate_multiple_select(self, question: ParsedQuestion) -> List[Dict[str, Any]]:
        """Validate Multiple Select question"""
        errors = []
        block_num = question.block_number

        # Must have at least two options
        if len(question.options) < 2:
            errors.append({
                'block': block_num,
                'field': 'options',
                'message': 'Multiple Select must have at least two options'
            })

        # Must have at least one correct answer
        if len(question.correct_answers) < 1:
            errors.append({
                'block': block_num,
                'field': 'ANSWER',
                'message': 'Multiple Select must have at least one correct answer'
            })

        # Every correct answer must correspond to an existing option
        for correct in question.correct_answers:
            if correct not in question.options:
                errors.append({
                    'block': block_num,
                    'field': 'ANSWER',
                    'message': f'Correct answer "{correct}" not found in options'
                })

        return errors

    def to_question_data(self, parsed: ParsedQuestion) -> Dict[str, Any]:
        """Convert ParsedQuestion to Question model data"""
        return {
            'question_text': parsed.question_text,
            'question_type': parsed.question_type,
            'options': parsed.options,
            'correct_answers': parsed.correct_answers,
            'marks': parsed.marks,
            'topic': parsed.topic,
            'difficulty': parsed.difficulty,
        }