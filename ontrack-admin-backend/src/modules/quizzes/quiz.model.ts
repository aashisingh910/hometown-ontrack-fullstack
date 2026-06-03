import mongoose, { Document, Schema } from 'mongoose';
import { ContentStatus } from '../../common/constants/status';

interface IQuestion {
  questionText: string;
  questionType: 'MCQ' | 'TRUE_FALSE';
  options: string[];
  correctAnswer: string;
  marks: number;
}

export interface IQuiz extends Document {
  courseId?: mongoose.Types.ObjectId;
  title: string;
  questions: IQuestion[];
  totalMarks: number;
  passingMarks: number;
  createdBy: mongoose.Types.ObjectId;
  status: ContentStatus;
  createdAt: Date;
  updatedAt: Date;
}

export interface IQuizAttempt extends Document {
  quizId: mongoose.Types.ObjectId;
  courseId?: mongoose.Types.ObjectId;
  userId: mongoose.Types.ObjectId;
  answers: Record<string, string>;
  score: number;
  percentage: number;
  passed: boolean;
  attemptedAt: Date;
}

const QuestionSchema = new Schema<IQuestion>({
  questionText: { type: String, required: true },
  questionType: { type: String, enum: ['MCQ', 'TRUE_FALSE'], default: 'MCQ' },
  options: [String],
  correctAnswer: String,
  marks: { type: Number, default: 1 },
});

const QuizSchema = new Schema<IQuiz>(
  {
    courseId: { type: Schema.Types.ObjectId, ref: 'Course' },
    title: { type: String, required: true, trim: true },
    questions: [QuestionSchema],
    totalMarks: { type: Number, default: 0 },
    passingMarks: { type: Number, default: 0 },
    createdBy: { type: Schema.Types.ObjectId, ref: 'User', required: true },
    status: { type: String, enum: Object.values(ContentStatus), default: ContentStatus.DRAFT },
  },
  { timestamps: true }
);

const QuizAttemptSchema = new Schema<IQuizAttempt>(
  {
    quizId: { type: Schema.Types.ObjectId, ref: 'Quiz', required: true },
    courseId: { type: Schema.Types.ObjectId, ref: 'Course' },
    userId: { type: Schema.Types.ObjectId, ref: 'User', required: true },
    answers: { type: Map, of: String },
    score: { type: Number, default: 0 },
    percentage: { type: Number, default: 0 },
    passed: { type: Boolean, default: false },
    attemptedAt: { type: Date, default: Date.now },
  },
  { timestamps: true }
);

export const QuizModel = mongoose.model<IQuiz>('Quiz', QuizSchema);
export const QuizAttemptModel = mongoose.model<IQuizAttempt>('QuizAttempt', QuizAttemptSchema);
