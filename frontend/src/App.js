import React, { useState, useEffect } from "react";
import "./App.css";
import axios from "axios";
import { Card, CardContent, CardHeader, CardTitle } from "./components/ui/card";
import { Button } from "./components/ui/button";
import { Input } from "./components/ui/input";
import { Textarea } from "./components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "./components/ui/select";
import { Badge } from "./components/ui/badge";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "./components/ui/dialog";
import { Checkbox } from "./components/ui/checkbox";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "./components/ui/tabs";
import { Plus, Edit2, Trash2, CheckCircle2, Circle, LogOut, Calendar, Clock } from "lucide-react";
import { toast } from "./hooks/use-toast";
import { Toaster } from "./components/ui/toaster";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const priorityColors = {
  low: "bg-green-100 text-green-800 border-green-300",
  medium: "bg-yellow-100 text-yellow-800 border-yellow-300", 
  high: "bg-red-100 text-red-800 border-red-300"
};

const categoryColors = {
  personal: "bg-blue-100 text-blue-800 border-blue-300",
  work: "bg-purple-100 text-purple-800 border-purple-300",
  shopping: "bg-pink-100 text-pink-800 border-pink-300",
  health: "bg-emerald-100 text-emerald-800 border-emerald-300",
  other: "bg-gray-100 text-gray-800 border-gray-300"
};

const DAYS_OF_WEEK = [
  { value: "monday", label: "Monday" },
  { value: "tuesday", label: "Tuesday" },
  { value: "wednesday", label: "Wednesday" },
  { value: "thursday", label: "Thursday" },
  { value: "friday", label: "Friday" },
  { value: "saturday", label: "Saturday" },
  { value: "sunday", label: "Sunday" }
];

// Auth Components
const AuthForm = ({ isLogin, onSubmit, loading }) => {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const handleSubmit = (e) => {
    e.preventDefault();
    onSubmit({ email, password });
  };

  return (
    <Card className="w-full max-w-md mx-auto bg-white/90 backdrop-blur-sm border-0 shadow-2xl">
      <CardHeader className="text-center pb-4">
        <CardTitle className="text-2xl font-bold text-gray-900">
          {isLogin ? "Welcome Back" : "Create Account"}
        </CardTitle>
        <p className="text-gray-600">
          {isLogin ? "Sign in to your account" : "Sign up to get started"}
        </p>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <Input
              type="email"
              placeholder="Email address"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              data-testid="auth-email-input"
              className="w-full"
            />
          </div>
          <div>
            <Input
              type="password"
              placeholder="Password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              data-testid="auth-password-input"
              className="w-full"
            />
          </div>
          <Button
            type="submit"
            disabled={loading}
            data-testid="auth-submit-button"
            className="w-full bg-blue-600 hover:bg-blue-700 text-white py-2 font-medium"
          >
            {loading ? "Loading..." : isLogin ? "Sign In" : "Sign Up"}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
};

function App() {
  // Auth State
  const [user, setUser] = useState(null);
  const [authLoading, setAuthLoading] = useState(true);
  const [isLogin, setIsLogin] = useState(true);

  // Task State
  const [tasks, setTasks] = useState([]);
  const [weeklyTasks, setWeeklyTasks] = useState({});
  const [filteredTasks, setFilteredTasks] = useState([]);
  const [loading, setLoading] = useState(false);
  const [activeFilter, setActiveFilter] = useState("all");
  const [viewMode, setViewMode] = useState("weekly"); // daily, weekly
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [editingTask, setEditingTask] = useState(null);
  const [formData, setFormData] = useState({
    title: "",
    description: "",
    priority: "medium",
    category: "personal",
    task_type: "one_time",
    days_of_week: []
  });

  // Set up axios interceptor for auth
  useEffect(() => {
    const token = localStorage.getItem("token");
    if (token) {
      axios.defaults.headers.common["Authorization"] = `Bearer ${token}`;
    }

    // Response interceptor to handle auth errors
    axios.interceptors.response.use(
      (response) => response,
      (error) => {
        if (error.response?.status === 401) {
          handleLogout();
        }
        return Promise.reject(error);
      }
    );
  }, []);

  // Check if user is logged in on app load
  useEffect(() => {
    const token = localStorage.getItem("token");
    const userData = localStorage.getItem("user");
    
    if (token && userData) {
      setUser(JSON.parse(userData));
      axios.defaults.headers.common["Authorization"] = `Bearer ${token}`;
    }
    setAuthLoading(false);
  }, []);

  // Fetch tasks when user changes or view mode changes
  useEffect(() => {
    if (user) {
      fetchTasks();
    }
  }, [user, viewMode]);

  // Filter tasks based on active filter
  useEffect(() => {
    let filtered = tasks;
    
    switch (activeFilter) {
      case "active":
        filtered = tasks.filter(task => !task.completed);
        break;
      case "completed":
        filtered = tasks.filter(task => task.completed);
        break;
      default:
        filtered = tasks;
    }
    
    setFilteredTasks(filtered);
  }, [tasks, activeFilter]);

  // Auth Functions
  const handleAuth = async (authData) => {
    try {
      setAuthLoading(true);
      const endpoint = isLogin ? "/auth/login" : "/auth/register";
      const response = await axios.post(`${API}${endpoint}`, authData);
      
      const { access_token, user_id, email } = response.data;
      
      // Store auth data
      localStorage.setItem("token", access_token);
      localStorage.setItem("user", JSON.stringify({ user_id, email }));
      
      // Set axios header
      axios.defaults.headers.common["Authorization"] = `Bearer ${access_token}`;
      
      // Set user state
      setUser({ user_id, email });
      
      toast({
        title: "Success",
        description: isLogin ? "Welcome back!" : "Account created successfully!"
      });
      
    } catch (error) {
      console.error("Auth error:", error);
      toast({
        title: "Error",
        description: error.response?.data?.detail || "Authentication failed",
        variant: "destructive"
      });
    } finally {
      setAuthLoading(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    delete axios.defaults.headers.common["Authorization"];
    setUser(null);
    setTasks([]);
    toast({
      title: "Logged out",
      description: "You have been logged out successfully"
    });
  };

  // Task Functions
  const fetchTasks = async () => {
    try {
      setLoading(true);
      
      if (viewMode === "weekly") {
        // Fetch organized weekly tasks
        const response = await axios.get(`${API}/tasks/weekly-organized`);
        setWeeklyTasks(response.data.days || {});
        // Also fetch all weekly tasks for filtering
        const allWeeklyResponse = await axios.get(`${API}/tasks?mode=weekly`);
        setTasks(allWeeklyResponse.data);
      } else {
        // Fetch daily tasks
        const params = new URLSearchParams({ mode: viewMode });
        const response = await axios.get(`${API}/tasks?${params}`);
        setTasks(response.data);
      }
    } catch (error) {
      console.error("Error fetching tasks:", error);
      toast({
        title: "Error",
        description: "Failed to fetch tasks",
        variant: "destructive"
      });
    } finally {
      setLoading(false);
    }
  };

  // Create or update task
  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!formData.title.trim()) {
      toast({
        title: "Error",
        description: "Task title is required",
        variant: "destructive"
      });
      return;
    }

    if (formData.days_of_week.length === 0) {
      toast({
        title: "Error", 
        description: "Please select at least one day",
        variant: "destructive"
      });
      return;
    }

    try {
      if (editingTask) {
        // Update task
        await axios.put(`${API}/tasks/${editingTask.id}`, formData);
        toast({
          title: "Success",
          description: "Task updated successfully"
        });
      } else {
        // Create new task
        await axios.post(`${API}/tasks`, formData);
        toast({
          title: "Success", 
          description: "Task created successfully"
        });
      }
      
      fetchTasks();
      resetForm();
      setIsDialogOpen(false);
    } catch (error) {
      console.error("Error saving task:", error);
      toast({
        title: "Error",
        description: "Failed to save task",
        variant: "destructive"
      });
    }
  };

  // Toggle task completion
  const toggleTask = async (taskId) => {
    try {
      await axios.post(`${API}/tasks/${taskId}/toggle`);
      fetchTasks();
      toast({
        title: "Success",
        description: "Task status updated"
      });
    } catch (error) {
      console.error("Error toggling task:", error);
      toast({
        title: "Error",
        description: "Failed to update task",
        variant: "destructive"
      });
    }
  };

  // Delete task
  const deleteTask = async (taskId) => {
    try {
      await axios.delete(`${API}/tasks/${taskId}`);
      fetchTasks();
      toast({
        title: "Success",
        description: "Task deleted successfully"
      });
    } catch (error) {
      console.error("Error deleting task:", error);
      toast({
        title: "Error",
        description: "Failed to delete task",
        variant: "destructive"
      });
    }
  };

  // Reset form
  const resetForm = () => {
    setFormData({
      title: "",
      description: "",
      priority: "medium",
      category: "personal",
      task_type: "one_time",
      days_of_week: []
    });
    setEditingTask(null);
  };

  // Edit task
  const startEditTask = (task) => {
    setFormData({
      title: task.title,
      description: task.description || "",
      priority: task.priority,
      category: task.category,
      task_type: task.task_type || "one_time",
      days_of_week: task.days_of_week || []
    });
    setEditingTask(task);
    setIsDialogOpen(true);
  };

  // Handle day selection
  const toggleDay = (day) => {
    setFormData(prev => ({
      ...prev,
      days_of_week: prev.days_of_week.includes(day)
        ? prev.days_of_week.filter(d => d !== day)
        : [...prev.days_of_week, day]
    }));
  };

  // Statistics
  const completedCount = tasks.filter(task => task.completed).length;
  const totalCount = tasks.length;
  const activeCount = totalCount - completedCount;

  // Show loading screen during auth check
  if (authLoading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600 font-medium">Loading...</p>
        </div>
      </div>
    );
  }

  // Show auth form if not logged in
  if (!user) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50 flex items-center justify-center px-4">
        <div className="w-full max-w-md">
          <AuthForm 
            isLogin={isLogin} 
            onSubmit={handleAuth} 
            loading={authLoading} 
          />
          <div className="text-center mt-6">
            <Button
              variant="ghost"
              onClick={() => setIsLogin(!isLogin)}
              data-testid="auth-toggle-button"
              className="text-blue-600 hover:text-blue-700"
            >
              {isLogin 
                ? "Don't have an account? Sign up" 
                : "Already have an account? Sign in"}
            </Button>
          </div>
        </div>
        <Toaster />
      </div>
    );
  }

  // Main app interface
  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50">
      <div className="container mx-auto px-4 py-8 max-w-5xl">
        {/* Header with User Info */}
        <div className="flex justify-between items-center mb-6">
          <div>
            <h1 className="text-4xl font-bold text-gray-900 font-montserrat">
              My Tasks
            </h1>
            <p className="text-gray-600">Welcome back, {user.email}!</p>
          </div>
          <Button
            onClick={handleLogout}
            variant="outline"
            data-testid="logout-button"
            className="flex items-center gap-2 hover:bg-red-50 hover:text-red-700 hover:border-red-300"
          >
            <LogOut className="w-4 h-4" />
            Logout
          </Button>
        </div>

        {/* View Mode Selector */}
        <Card className="mb-6 bg-white/80 backdrop-blur-sm border-0 shadow-lg">
          <CardContent className="p-6">
            <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
              <div>
                <h3 className="text-lg font-semibold text-gray-900 mb-2">Task View</h3>
                <Tabs value={viewMode} onValueChange={setViewMode} className="w-full sm:w-auto">
                  <TabsList className="grid w-full grid-cols-2 sm:w-auto">
                    <TabsTrigger value="daily" data-testid="view-daily" className="flex items-center gap-2">
                      <Clock className="w-4 h-4" />
                      Daily
                    </TabsTrigger>
                    <TabsTrigger value="weekly" data-testid="view-weekly" className="flex items-center gap-2">
                      <Calendar className="w-4 h-4" />
                      Weekly
                    </TabsTrigger>
                  </TabsList>
                </Tabs>
              </div>
              
              {/* Stats */}
              <div className="flex gap-6">
                <div className="text-center">
                  <div className="text-2xl font-bold text-blue-600">{totalCount}</div>
                  <div className="text-sm text-gray-500">Total</div>
                </div>
                <div className="text-center">
                  <div className="text-2xl font-bold text-orange-600">{activeCount}</div>
                  <div className="text-sm text-gray-500">Active</div>
                </div>
                <div className="text-center">
                  <div className="text-2xl font-bold text-green-600">{completedCount}</div>
                  <div className="text-sm text-gray-500">Completed</div>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Actions */}
        <div className="flex flex-col sm:flex-row justify-between items-center gap-4 mb-6">
          <Dialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
            <DialogTrigger asChild>
              <Button 
                data-testid="add-task-button"
                onClick={() => resetForm()}
                className="bg-blue-600 hover:bg-blue-700 text-white px-6 py-2 rounded-full font-medium transition-all duration-200 hover:shadow-lg"
              >
                <Plus className="w-5 h-5 mr-2" />
                Add New Task
              </Button>
            </DialogTrigger>
            <DialogContent className="sm:max-w-md">
              <DialogHeader>
                <DialogTitle>
                  {editingTask ? "Edit Task" : "Create New Task"}
                </DialogTitle>
              </DialogHeader>
              <form onSubmit={handleSubmit} className="space-y-4">
                <div>
                  <Input
                    data-testid="task-title-input"
                    placeholder="Task title"
                    value={formData.title}
                    onChange={(e) => setFormData({...formData, title: e.target.value})}
                    className="w-full"
                  />
                </div>
                <div>
                  <Textarea
                    data-testid="task-description-input"
                    placeholder="Task description (optional)"
                    value={formData.description}
                    onChange={(e) => setFormData({...formData, description: e.target.value})}
                    className="w-full min-h-[80px]"
                  />
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <Select 
                      value={formData.priority} 
                      onValueChange={(value) => setFormData({...formData, priority: value})}
                    >
                      <SelectTrigger data-testid="task-priority-select">
                        <SelectValue placeholder="Priority" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="low">Low Priority</SelectItem>
                        <SelectItem value="medium">Medium Priority</SelectItem>
                        <SelectItem value="high">High Priority</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                  <div>
                    <Select 
                      value={formData.category} 
                      onValueChange={(value) => setFormData({...formData, category: value})}
                    >
                      <SelectTrigger data-testid="task-category-select">
                        <SelectValue placeholder="Category" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="personal">Personal</SelectItem>
                        <SelectItem value="work">Work</SelectItem>
                        <SelectItem value="shopping">Shopping</SelectItem>
                        <SelectItem value="health">Health</SelectItem>
                        <SelectItem value="other">Other</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                </div>
                <div>
                  <Select 
                    value={formData.task_type} 
                    onValueChange={(value) => setFormData({...formData, task_type: value})}
                  >
                    <SelectTrigger data-testid="task-type-select">
                      <SelectValue placeholder="Task Type" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="one_time">One-time Task</SelectItem>
                      <SelectItem value="regular">Weekly Recurring</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                
                {/* Days of Week Selection */}
                <div>
                  <label className="text-sm font-medium text-gray-700 mb-2 block">
                    Select Days {formData.task_type === "regular" ? "(will repeat weekly)" : "(for this week)"}
                  </label>
                  <div className="grid grid-cols-2 gap-2">
                    {DAYS_OF_WEEK.map((day) => (
                      <div key={day.value} className="flex items-center space-x-2">
                        <Checkbox
                          id={day.value}
                          checked={formData.days_of_week.includes(day.value)}
                          onCheckedChange={() => toggleDay(day.value)}
                          data-testid={`day-${day.value}`}
                        />
                        <label
                          htmlFor={day.value}
                          className="text-sm font-medium leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70"
                        >
                          {day.label}
                        </label>
                      </div>
                    ))}
                  </div>
                </div>
                <div className="flex gap-3 pt-4">
                  <Button 
                    type="submit" 
                    data-testid="save-task-button"
                    className="flex-1 bg-blue-600 hover:bg-blue-700"
                  >
                    {editingTask ? "Update Task" : "Create Task"}
                  </Button>
                  <Button 
                    type="button" 
                    variant="outline" 
                    onClick={() => setIsDialogOpen(false)}
                    className="flex-1"
                    data-testid="cancel-task-button"
                  >
                    Cancel
                  </Button>
                </div>
              </form>
            </DialogContent>
          </Dialog>

          {/* Filter Tabs */}
          <Tabs value={activeFilter} onValueChange={setActiveFilter} className="w-full sm:w-auto">
            <TabsList className="grid w-full grid-cols-3 sm:w-auto">
              <TabsTrigger value="all" data-testid="filter-all">All</TabsTrigger>
              <TabsTrigger value="active" data-testid="filter-active">Active</TabsTrigger>
              <TabsTrigger value="completed" data-testid="filter-completed">Completed</TabsTrigger>
            </TabsList>
          </Tabs>
        </div>

        {/* Loading State */}
        {loading && (
          <div className="text-center py-8">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto mb-4"></div>
            <p className="text-gray-600">Loading tasks...</p>
          </div>
        )}

        {/* Tasks List */}
        {!loading && (
          <div className="space-y-4">
            {viewMode === "weekly" ? (
              // Weekly View - Organized by Days
              <div className="space-y-6">
                {DAYS_OF_WEEK.map((day) => {
                  const dayTasks = weeklyTasks[day.value] || [];
                  const filteredDayTasks = dayTasks.filter(task => {
                    if (activeFilter === "active") return !task.completed;
                    if (activeFilter === "completed") return task.completed;
                    return true;
                  });

                  return (
                    <Card key={day.value} className="bg-white/80 backdrop-blur-sm border-0 shadow-lg">
                      <CardHeader className="pb-4">
                        <CardTitle className="text-lg font-semibold text-gray-900 flex items-center justify-between">
                          <span className="capitalize">{day.label}</span>
                          <Badge variant="outline" className="text-xs">
                            {filteredDayTasks.length} task{filteredDayTasks.length !== 1 ? 's' : ''}
                          </Badge>
                        </CardTitle>
                      </CardHeader>
                      <CardContent className="pt-0">
                        {filteredDayTasks.length === 0 ? (
                          <p className="text-gray-500 text-sm py-4 text-center">
                            No tasks for {day.label.toLowerCase()}
                          </p>
                        ) : (
                          <div className="space-y-3">
                            {filteredDayTasks.map((task) => (
                              <div 
                                key={task.id}
                                className={`flex items-start gap-3 p-3 rounded-lg border ${
                                  task.completed ? 'bg-gray-50 opacity-75' : 'bg-white'
                                } hover:shadow-sm transition-all duration-200`}
                                data-testid={`task-card-${task.id}`}
                              >
                                <button
                                  onClick={() => toggleTask(task.id)}
                                  className={`mt-1 transition-colors duration-200 ${
                                    task.completed ? 'text-green-600' : 'text-gray-400 hover:text-green-600'
                                  }`}
                                  data-testid={`toggle-task-${task.id}`}
                                >
                                  {task.completed ? (
                                    <CheckCircle2 className="w-5 h-5" />
                                  ) : (
                                    <Circle className="w-5 h-5" />
                                  )}
                                </button>
                                
                                <div className="flex-1 min-w-0">
                                  <div className="flex flex-wrap items-center gap-2 mb-1">
                                    <h4 
                                      className={`font-medium ${
                                        task.completed 
                                          ? 'line-through text-gray-500' 
                                          : 'text-gray-900'
                                      }`}
                                    >
                                      {task.title}
                                    </h4>
                                    <Badge 
                                      className={`${priorityColors[task.priority]} text-xs px-2 py-1`}
                                    >
                                      {task.priority}
                                    </Badge>
                                    <Badge 
                                      className={`${categoryColors[task.category]} text-xs px-2 py-1`}
                                    >
                                      {task.category}
                                    </Badge>
                                    {task.task_type === "regular" && (
                                      <Badge className="bg-indigo-100 text-indigo-800 border-indigo-300 text-xs px-2 py-1">
                                        Weekly
                                      </Badge>
                                    )}
                                  </div>
                                  
                                  {task.description && (
                                    <p className={`text-sm text-gray-600 mb-2 ${task.completed ? 'line-through' : ''}`}>
                                      {task.description}
                                    </p>
                                  )}
                                  
                                  {task.days_of_week && task.days_of_week.length > 1 && (
                                    <div className="flex flex-wrap gap-1 mb-2">
                                      {task.days_of_week.map((taskDay) => (
                                        <Badge key={taskDay} variant="outline" className="text-xs">
                                          {taskDay.charAt(0).toUpperCase() + taskDay.slice(1, 3)}
                                        </Badge>
                                      ))}
                                    </div>
                                  )}
                                </div>
                                
                                <div className="flex gap-1">
                                  <Button
                                    variant="ghost"
                                    size="sm"
                                    onClick={() => startEditTask(task)}
                                    className="text-gray-500 hover:text-blue-600 hover:bg-blue-50 h-8 w-8 p-0"
                                    data-testid={`edit-task-${task.id}`}
                                  >
                                    <Edit2 className="w-3 h-3" />
                                  </Button>
                                  <Button
                                    variant="ghost"
                                    size="sm"
                                    onClick={() => deleteTask(task.id)}
                                    className="text-gray-500 hover:text-red-600 hover:bg-red-50 h-8 w-8 p-0"
                                    data-testid={`delete-task-${task.id}`}
                                  >
                                    <Trash2 className="w-3 h-3" />
                                  </Button>
                                </div>
                              </div>
                            ))}
                          </div>
                        )}
                      </CardContent>
                    </Card>
                  );
                })}
              </div>
            ) : (
              // Daily View - Simple List
              <div className="space-y-4">
                {filteredTasks.length === 0 ? (
                  <Card className="p-8 text-center bg-white/80 backdrop-blur-sm border-0 shadow-lg">
                    <div className="text-gray-400 mb-4">
                      <Circle className="w-16 h-16 mx-auto mb-4" />
                    </div>
                    <h3 className="text-lg font-medium text-gray-900 mb-2">
                      No tasks for today
                    </h3>
                    <p className="text-gray-500">
                      Create your first task for today or switch to weekly view!
                    </p>
                  </Card>
                ) : (
                  filteredTasks.map((task) => (
                    <Card 
                      key={task.id} 
                      className={`bg-white/80 backdrop-blur-sm border-0 shadow-lg transition-all duration-200 hover:shadow-xl ${
                        task.completed ? 'opacity-75' : ''
                      }`}
                      data-testid={`task-card-${task.id}`}
                    >
                      <CardContent className="p-6">
                        <div className="flex items-start gap-4">
                          <button
                            onClick={() => toggleTask(task.id)}
                            className={`mt-1 transition-colors duration-200 ${
                              task.completed ? 'text-green-600' : 'text-gray-400 hover:text-green-600'
                            }`}
                            data-testid={`toggle-task-${task.id}`}
                          >
                            {task.completed ? (
                              <CheckCircle2 className="w-6 h-6" />
                            ) : (
                              <Circle className="w-6 h-6" />
                            )}
                          </button>
                          
                          <div className="flex-1 min-w-0">
                            <div className="flex flex-wrap items-center gap-2 mb-2">
                              <h3 
                                className={`text-lg font-semibold ${
                                  task.completed 
                                    ? 'line-through text-gray-500' 
                                    : 'text-gray-900'
                                }`}
                              >
                                {task.title}
                              </h3>
                              <Badge 
                                className={`${priorityColors[task.priority]} text-xs px-2 py-1`}
                              >
                                {task.priority}
                              </Badge>
                              <Badge 
                                className={`${categoryColors[task.category]} text-xs px-2 py-1`}
                              >
                                {task.category}
                              </Badge>
                              {task.task_type === "regular" && (
                                <Badge className="bg-indigo-100 text-indigo-800 border-indigo-300 text-xs px-2 py-1">
                                  Weekly
                                </Badge>
                              )}
                            </div>
                            
                            {task.description && (
                              <p className={`text-gray-600 mb-3 ${task.completed ? 'line-through' : ''}`}>
                                {task.description}
                              </p>
                            )}
                            
                            {task.days_of_week && task.days_of_week.length > 0 && (
                              <div className="flex flex-wrap gap-1 mb-3">
                                <span className="text-xs text-gray-500 mr-2">Days:</span>
                                {task.days_of_week.map((day) => (
                                  <Badge key={day} variant="outline" className="text-xs">
                                    {day.charAt(0).toUpperCase() + day.slice(1)}
                                  </Badge>
                                ))}
                              </div>
                            )}
                            
                            <div className="text-xs text-gray-400">
                              Created {new Date(task.created_at).toLocaleDateString()}
                              {task.updated_at !== task.created_at && (
                                <span> • Updated {new Date(task.updated_at).toLocaleDateString()}</span>
                              )}
                            </div>
                          </div>
                          
                          <div className="flex gap-2">
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => startEditTask(task)}
                              className="text-gray-500 hover:text-blue-600 hover:bg-blue-50"
                              data-testid={`edit-task-${task.id}`}
                            >
                              <Edit2 className="w-4 h-4" />
                            </Button>
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => deleteTask(task.id)}
                              className="text-gray-500 hover:text-red-600 hover:bg-red-50"
                              data-testid={`delete-task-${task.id}`}
                            >
                              <Trash2 className="w-4 h-4" />
                            </Button>
                          </div>
                        </div>
                      </CardContent>
                    </Card>
                  ))
                )}
              </div>
            )}
          </div>
        )}
        
        {/* Progress indicator */}
        {!loading && totalCount > 0 && (
          <Card className="mt-8 bg-white/80 backdrop-blur-sm border-0 shadow-lg">
            <CardContent className="p-6">
              <div className="flex justify-between items-center mb-3">
                <span className="text-sm font-medium text-gray-700">Progress</span>
                <span className="text-sm text-gray-500">
                  {completedCount} of {totalCount} tasks completed
                </span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-2">
                <div 
                  className="bg-gradient-to-r from-green-500 to-emerald-600 h-2 rounded-full transition-all duration-500 ease-out"
                  style={{ width: `${totalCount > 0 ? (completedCount / totalCount) * 100 : 0}%` }}
                ></div>
              </div>
            </CardContent>
          </Card>
        )}
      </div>
      
      <Toaster />
    </div>
  );
}

export default App;