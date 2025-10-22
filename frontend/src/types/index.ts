export enum UserType {
  SEEKER = 'seeker',
  HELPER = 'helper',
  BOTH = 'both'
}

export enum MissionUrgency {
  URGENT = 'urgent',
  EXPRESS = 'express',
  STANDARD = 'standard'
}

export enum MissionStatus {
  PENDING = 'pending',
  ACCEPTED = 'accepted',
  IN_PROGRESS = 'in_progress',
  COMPLETED = 'completed',
  CANCELLED = 'cancelled'
}

export interface Location {
  lat: number;
  lng: number;
  address?: string;
}

export interface User {
  id: string;
  name: string;
  email: string;
  phone: string;
  user_type: UserType;
  is_available: boolean;
  rating: number;
  completed_missions: number;
  profile_photo?: string;
  location?: Location;
  created_at: string;
}

export interface Mission {
  id: string;
  seeker_id: string;
  seeker_name: string;
  helper_id?: string;
  helper_name?: string;
  title: string;
  description: string;
  category: string;
  urgency: MissionUrgency;
  location: Location;
  status: MissionStatus;
  price_offered: number;
  created_at: string;
  accepted_at?: string;
  completed_at?: string;
}

export interface Message {
  id: string;
  mission_id: string;
  sender_id: string;
  sender_name: string;
  receiver_id: string;
  message: string;
  timestamp: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}
