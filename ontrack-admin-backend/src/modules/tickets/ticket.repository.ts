
import { TicketModel, ITicket } from './ticket.model';


export class TicketRepository {
  async findAll(filter: any, skip: number, limit: number) {
    const [data, total] = await Promise.all([
      TicketModel.find(filter)
        .populate('raisedBy','fullName employeeCode')
        .populate('assignedTo','fullName')
        .populate('storeId','storeName storeCode')
        .skip(skip).limit(limit).sort({ createdAt: -1 }),
      TicketModel.countDocuments(filter),
    ]);
    return { data, total };
  }
  async findById(id: string) {
    return TicketModel.findById(id)
      .populate('raisedBy','fullName employeeCode')
      .populate('assignedTo','fullName')
      .populate('storeId','storeName')
      .populate('comments.userId','fullName');
  }
  async update(id: string, data: Partial<ITicket>) { return TicketModel.findByIdAndUpdate(id, data, { new: true }); }
  async countByStatus(filter: any) {
    return TicketModel.aggregate([{ $match: filter }, { $group: { _id: '$status', count: { $sum: 1 } } }]);
  }
  async countDocuments(filter: any) { return TicketModel.countDocuments(filter); }
}
export const ticketRepository = new TicketRepository();
