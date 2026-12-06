/**
 * Dashboard.jsx
 *
 * Main dashboard page for authenticated users.
 *
 * Features:
 * - Fetches and displays user-specific dashboard data including test statistics, progress, weak topics, recent activities, and recommended resources.
 * - Handles grade/exam selection via Sidebar, which updates the dashboard data.
 * - Allows users to generate AI-powered tests based on their selected category.
 * - Handles loading and error states while fetching data from the backend.
 * - Uses Firebase authentication to retrieve the user's ID token for secure backend API requests.
 * - Responsive layout with Navbar, Sidebar, MainContent, and Footer components.
 *
 * State:
 * - name: User display name.
 * - grade, examtype, category: User's selected grade/exam/category.
 * - totalTestsTaken: Number of tests taken by the user.
 * - AverageAccuracy: User's average accuracy.
 * - WeakTopics: Number of weak topics (derived from topicsToFocus).
 * - Progress: Object mapping topic names to user accuracy.
 * - recentActivities: Array of recent test/activity objects.
 * - topicsToFocus: Array of topics with low performance.
 * - resources: Static array of resource objects for display.
 * - loading: Boolean flag for data fetch status.
 * - error: Any error encountered during data fetch.
 *
 * Usage:
 * Place this component on the /dashboard route to provide users with a personalized dashboard experience.
 */
import React, { useEffect, useState } from 'react'
import Footer from '../components/Footer';
import Navbar2 from '../components/Navbar2';
import Sidebar from '../components/Sidebar';
import MainContent from '../components/MainContent';
import axios from 'axios';
import { useRouter } from 'next/navigation';
import { getAuth } from "firebase/auth";

function Dashboard(){
  const router = useRouter(); // Initialize with default name
  const [name, setName] = useState("John Doe"); // Initialize with default name // Initialize with default name
  const [grade, setGrade] = useState("");
  const [examtype, setExamType] = useState("");
  const [category, setCategory] = useState(""); // Initialize with default name

  // Define state variables for dashboard data
  const [totalTestsTaken, settotalTestsTaken] = useState(0); // Add state for total tests taken
  const [AverageAccuracy, setAverageAccuracy] = useState(0); // Add state for average accuracy
  const [WeakTopics, setWeakTopics] = useState([]); // Add state for weak topics
  const [Progress, setProgress] = useState({});
  const [recentActivities, setRecentActivities] = useState([]);
  const [topicsToFocus, setTopicsToFocus] = useState([]); // Corrected variable name for clarity
  const [loading, setLoading] = useState(true); // Add loading state
  const [error, setError] = useState(null); // Add error state

  const handleGradeChange = (event) => {
    setCategory(event.target.value);
    setGrade(event.target.value)
    setExamType("")
  };

  const handleExamTypeChange = (event) => {
    setCategory(event.target.value);
    setExamType(event.target.value)
    setGrade("")
  };

  useEffect(() => {
    const fetchDashboardData = async () => {
      try {
        // Get Firebase ID token
        const auth = getAuth();
        const user = auth.currentUser;
        if (!user) {
          throw new Error("User not logged in");
        }

        const token = await user.getIdToken();

        const res = await axios.post(`/api/proxy/api/dashboard-data`,
          {
          category:category
        },
      {
            headers: {
              Authorization: `Bearer ${token}`
            }
          }
        );
        
        if (res.data) {
          const { totalTestsTaken, AverageAccuracy, Progress, recentActivities, topicsToFocus, UserName } = res.data;
          
          // Update state with fetched data
          settotalTestsTaken(totalTestsTaken || 0);
          setAverageAccuracy(AverageAccuracy || 0);
          setProgress(Progress || {});
          setWeakTopics(topicsToFocus?.length || 0);
          setRecentActivities(recentActivities || []);
          setTopicsToFocus(topicsToFocus || []);
          setName(UserName || "User");
        }
        setLoading(false);
      } catch (err) {
        console.error('Error fetching dashboard data:', err);
        setError(err);
        setLoading(false);
      }
    };
    
    fetchDashboardData();
  }, [category]);

  const resources = [
    {
      id: 1,
      title: "Mathematics Formula Sheet",
      description: "Comprehensive collection of important formulas",
      type: "PDF",
      subject: "Mathematics"
    },
    {
      id: 2,
      title: "Science Lab Manual",
      description: "Step-by-step guide for common experiments",
      type: "PDF",
      subject: "Science"
    },
    {
      id: 3,
      title: "History Timeline",
      description: "Chronological overview of important events",
      type: "PDF",
      subject: "History"
    },
    {
      id: 4,
      title: "Geography Maps",
      description: "Collection of important geographical maps",
      type: "PDF",
      subject: "Geography"
    }
  ];
  const handleGenerateTest = () => {
    if (category) {
      router.push(
        `/dashboard/test-preview?category=${encodeURIComponent(category)}`
      );
    } else {
      router.push("/dashboard/test-preview");
    }
  };


  if(loading){
  return(
    <div>Loading...</div>
  )}


  return (
    <div className="bg-white flex flex-col min-h-screen">
      <Navbar2 />
      <div className="flex flex-col md:flex-row flex-grow">
        <Sidebar grade={grade} examtype={examtype} handleGradeChange={handleGradeChange} handleExamTypeChange={handleExamTypeChange} />
        <MainContent totalTestsTaken={totalTestsTaken} AverageAccuracy={AverageAccuracy} WeakTopics={WeakTopics} name={name} Progress={Progress} recentActivities={recentActivities} topicsToFocus={topicsToFocus} resources={resources} handleGenerateTest={handleGenerateTest} selectedCategory={category}/>
      </div>
      <Footer />
    </div>
  );
};

export default Dashboard;
