import {
  createBrowserRouter,
  RouterProvider,
} from "react-router-dom";

import StudentLayout from "./layouts/StudentLayout";
import HomePage from "./pages/student/HomePage";
import JoinQuizPage from "./pages/student/JoinQuizPage";

const router = createBrowserRouter([
  {
    path: "/",
    element: <StudentLayout />,
    children: [
      {
        index: true,
        element: <HomePage />,
      },
      {
        path: "quiz/:quizId/join",
        element: <JoinQuizPage />,
      },
    ],
  },
]);

function App() {
  return <RouterProvider router={router} />;
}

export default App;