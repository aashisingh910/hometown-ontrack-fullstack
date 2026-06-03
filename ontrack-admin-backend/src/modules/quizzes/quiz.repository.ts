
import { QuizModel, QuizAttemptModel, IQuiz, IQuizAttempt } from './quiz.model';


export class QuizRepository {
  async findAll(filter: any, skip: number, limit: number) {
    const [data, total] = await Promise.all([
      QuizModel.find(filter).populate('createdBy', 'fullName').skip(skip).limit(limit).sort({ createdAt: -1 }),
      QuizModel.countDocuments(filter),
    ]);
    return { data, total };
  }
  async findById(id: string) { return QuizModel.findById(id); }
  async create(data: Partial<IQuiz>) { return QuizModel.create(data); }
  async update(id: string, data: Partial<IQuiz>) { return QuizModel.findByIdAndUpdate(id, data, { new: true }); }
  async delete(id: string) { return QuizModel.findByIdAndDelete(id); }
  async findAttempts(filter: any, skip: number, limit: number) {
    const [data, total] = await Promise.all([
      QuizAttemptModel.find(filter).populate('userId', 'fullName employeeCode').populate('quizId', 'title').skip(skip).limit(limit).sort({ attemptedAt: -1 }),
      QuizAttemptModel.countDocuments(filter),
    ]);
    return { data, total };
  }
}

export const quizRepository = new QuizRepository();
