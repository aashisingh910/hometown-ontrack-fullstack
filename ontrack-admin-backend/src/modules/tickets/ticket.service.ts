import { ticketRepository } from './ticket.repository';
import { getPaginationOptions, buildPaginatedResult } from '../../common/utils/pagination';
import { Request } from 'express';

export class TicketService {
  private buildFilter(req: Request) {
    const filter: Record<string, unknown> = {};
    const { status, storeId, priority, ticketType, search } = req.query;
    if (status) filter.status = status;
    if (storeId) filter.storeId = storeId;
    if (priority) filter.priority = priority;
    if (ticketType) filter.ticketType = ticketType;
    if (search) filter.$or = [{ title: { $regex: search, $options: 'i' } }, { description: { $regex: search, $options: 'i' } }];
    return filter;
  }

  async getAll(req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const filter = this.buildFilter(req);
    const { data, total } = await ticketRepository.findAll(filter, skip, limit);
    return buildPaginatedResult(data, total, { page, limit, skip });
  }
  async getById(id: string) {
    const t = await ticketRepository.findById(id);
    if (!t) throw new Error('Ticket not found');
    return t;
  }
  async getSummary(req: Request) {
    const filter = this.buildFilter(req);
    const counts = await ticketRepository.countByStatus(filter as any);
    const summary: Record<string, number> = {};
    counts.forEach((c: { _id: string; count: number }) => { summary[c._id] = c.count; });
    const total = await ticketRepository.countDocuments({});
    const open = await ticketRepository.countDocuments({ status: 'OPEN' });
    const urgent = await ticketRepository.countDocuments({ priority: 'URGENT', status: { $in: ['OPEN','IN_PROGRESS'] } });
    return { summary, total, open, urgent };
  }
  async assign(id: string, assignedTo: string) {
    const t = await ticketRepository.findById(id);
    if (!t) throw new Error('Ticket not found');
    return ticketRepository.update(id, { assignedTo: assignedTo as any, status: 'IN_PROGRESS' as any });
  }
  async updateStatus(id: string, status: string) {
    const t = await ticketRepository.findById(id);
    if (!t) throw new Error('Ticket not found');
    return ticketRepository.update(id, { status: status as any });
  }
  async addComment(id: string, userId: string, message: string) {
    const t = await ticketRepository.findById(id);
    if (!t) throw new Error('Ticket not found');
    t.comments.push({ userId: userId as any, message, createdAt: new Date() });
    return t.save();
  }
}
export const ticketService = new TicketService();
