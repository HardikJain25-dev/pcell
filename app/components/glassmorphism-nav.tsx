"use client"

import { useState, useEffect, useRef } from "react"
import { usePathname } from "next/navigation"
import { Menu, X, ArrowRight } from "lucide-react"
import Image from "next/image"
import Link from "next/link"

const navigation = [
  { name: "Home", href: "/" },
  { name: "About", href: "/about" },
  { name: "Events", href: "/events" },
  { name: "Team", href: "/team" },
  { name: "Recruiter", href: "/recruiter" },
  { name: "Drive", href: "/drive" },
  { name: "Statistics", href: "/statistics" },
]

export function GlassmorphismNav() {
  const [isOpen, setIsOpen] = useState(false)
  const [isVisible, setIsVisible] = useState(true)
  const [hasLoaded, setHasLoaded] = useState(false)
  const lastScrollY = useRef(0)
  const pathname = usePathname()

  useEffect(() => {
    const timer = setTimeout(() => {
      setHasLoaded(true)
    }, 100)

     const controlNavbar = () => {
       if (typeof window !== "undefined") {
         const currentScrollY = window.scrollY

         // Only hide/show after scrolling past 50px to avoid flickering at top
         if (currentScrollY > 50) {
           if (currentScrollY > lastScrollY.current && currentScrollY - lastScrollY.current > 5) {
             // Scrolling down - hide navbar
             setIsVisible(false)
           } else if (lastScrollY.current - currentScrollY > 5) {
             // Scrolling up - show navbar
             setIsVisible(true)
           }
         } else {
           // Always show navbar when near top
           setIsVisible(true)
         }

         lastScrollY.current = currentScrollY
       }
     }

    if (typeof window !== "undefined") {
      window.addEventListener("scroll", controlNavbar, { passive: true })
      // console.log("[v0] Scroll listener added")

      return () => {
        window.removeEventListener("scroll", controlNavbar)
        clearTimeout(timer)
        // console.log("[v0] Scroll listener removed")
      }
    }

    return () => clearTimeout(timer)
  }, []) // Removed lastScrollY dependency to prevent infinite re-renders

  const scrollToTop = () => {
    // console.log("[v0] Scrolling to top")
    window.scrollTo({ top: 0, behavior: "smooth" })
  }

  const scrollToSection = (href: string) => {
    if (href.startsWith("/")) {
      return
    }

    // console.log("[v0] Attempting to scroll to:", href)
    const element = document.querySelector(href)
    if (element) {
      // console.log("[v0] Found element:", element)

      const rect = element.getBoundingClientRect()
      const currentScrollY = window.pageYOffset || document.documentElement.scrollTop
      const elementAbsoluteTop = rect.top + currentScrollY
      const navbarHeight = 100
      const targetPosition = Math.max(0, elementAbsoluteTop - navbarHeight)

      // console.log("[v0] Element rect.top:", rect.top)
      // console.log("[v0] Current scroll position:", currentScrollY)
      // console.log("[v0] Element absolute top:", elementAbsoluteTop)
      // console.log("[v0] Target scroll position:", targetPosition)

      window.scrollTo({
        top: targetPosition,
        behavior: "smooth",
      })
    } else {
      // console.log("[v0] Element not found for:", href)
    }
    setIsOpen(false)
  }

  return (
    <>
      <nav
        className={`fixed top-4 md:top-8 left-1/2 -translate-x-1/2 z-50 transition-all duration-500 ${
          isVisible ? "translate-y-0 opacity-100" : "-translate-y-20 md:-translate-y-24 opacity-0"
        } ${hasLoaded ? "opacity-100 translate-y-0" : "opacity-0 translate-y-4"}`}
        style={{
          transition: hasLoaded ? "all 0.5s ease-out" : "opacity 0.8s ease-out, transform 0.8s ease-out",
        }}
      >
        {/* Main Navigation */}
        <div className="w-[90vw] max-w-xs md:max-w-4xl mx-auto">
          <div className="bg-white/10 backdrop-blur-lg border border-white/15 rounded-full px-4 py-3 md:px-6 md:py-2 dark:text-black dark:hover:text-black">
            <div className="flex items-center justify-between">
              {/* Logo */}
              
              <Link
                href="/"
                className="flex items-center hover:scale-105 transition-transform duration-200 cursor-pointer"
              >
                <div className="w-10 h-10 md:w-12 md:h-12 flex items-center justify-between gap-1">
                  <Image
                    src="/pcell.webp"
                    alt="Cliste"
                    width={40}
                    height={40}
                    className="w-full h-full object-cover rounded-full"
                  />
                  <Image
                    src="/shyamlal.avif"
                    alt="Cliste"
                    width={50}
                    height={60}
                    className="w-full h-full object-contain rounded-full"
                  />
                </div>
              </Link>
                {/* <div className="text-white/80 bold text-xl" >The Placement Cell</div> */}
              {/* Desktop Navigation */}
              <div className="hidden md:flex items-center space-x-8">
                {navigation.map((item) => {
                  if (!item.href.startsWith("/")) {
                    return (
                      <button
                        key={item.name}
                        onClick={() => scrollToSection(item.href)}
                        className="text-black hover:text-slate hover:scale-105 transition-all duration-200 font-medium cursor-pointer"
                      >
                        {item.name}
                      </button>
                    )
                  }

                  const isActive =
                    item.href === "/"
                      ? pathname === "/"
                      : pathname === item.href || pathname?.startsWith(`${item.href}/`)

                  return (
                    <Link
                      key={item.name}
                      href={item.href}
                      aria-current={isActive ? "page" : undefined}
                      className={`relative text-black hover:text-black hover:scale-115 transition-all duration-200 cursor-pointer dark:text-black dark:hover:text-white ${
                        isActive
                          ? "font-semibold after:absolute after:left-0 after:-bottom-1 after:h-0.5 after:w-full after:rounded-full after:bg-black"
                          : "font-medium"
                      }`}
                    >
                      {item.name}
                    </Link>
                  )
                })}
              </div>

              {/* Desktop CTA Button */}
              <div className="hidden md:block">
                <button
                  className="relative bg-white hover:bg-gray-50 text-black font-medium px-6 py-2 rounded-full flex items-center transition-all duration-300 hover:scale-105 hover:shadow-lg cursor-pointer group"
                  onClick={() => window.open("https://forms.gle/DzEbFPkoFPzMva6s5", "_blank")} // here link to be added for the join us 
                >
                  <span className="mr-2">Join Us</span>
                  <ArrowRight size={16} className="transition-transform duration-300 group-hover:translate-x-1" />
                </button>
              </div>

              {/* Mobile Menu Button */}
              <button
                onClick={() => setIsOpen(!isOpen)}
                className="md:hidden text-black hover:scale-110 transition-transform duration-200 cursor-pointer dark:text-white "
              >
                <div className="relative w-6 h-6 ">
                  <Menu
                    size={24}
                    className={`absolute inset-0 transition-all duration-300 ${
                      isOpen ? "opacity-0 rotate-180 scale-75" : "opacity-100 rotate-0 scale-100"
                    }`}
                  />
                  <X
                    size={24}
                    className={`absolute inset-0 transition-all duration-300 ${
                      isOpen ? "opacity-100 rotate-0 scale-100" : "opacity-0 -rotate-180 scale-75"
                    }`}
                  />
                </div>
              </button>
            </div>
          </div>
        </div>

        <div className="md:hidden relative">
          {/* Backdrop overlay */}
          <div
            className={`fixed inset-0  backdrop-blur-lg transition-all duration-300 ${
              isOpen ? "opacity-100" : "opacity-0 pointer-events-none"
            }`}
            onClick={() => setIsOpen(false)}
            style={{ top: "0", left: "0", right: "0", bottom: "0", zIndex: -1 }}
          />

          {/* Menu container */}
          <div
            className={`mt-2 w-[90vw] max-w-xs mx-auto transition-all duration-500 ease-out transform-gpu ${
              isOpen ? "opacity-100 translate-y-0 scale-100" : "opacity-0 -translate-y-8 scale-95 pointer-events-none"
            }`}
          >

            <div className="bg-white/0 backdrop-blur-md border border-white/20 rounded-2xl p-4 shadow-2xl ">
              <div className="flex flex-col space-y-1">
                {navigation.map((item, index) => {
                  if (!item.href.startsWith("/")) {
                    return (
                      <button
                        key={item.name}
                        onClick={() => scrollToSection(item.href)}
                        className={`text-black hover:text-white hover:bg-white/10 rounded-lg px-3 py-3 text-left transition-all duration-300 font-medium cursor-pointer transform hover:scale-[1.02] hover:translate-x-1 ${
                          isOpen ? "animate-mobile-menu-item" : ""
                        }`}
                        style={{
                          animationDelay: isOpen ? `${index * 80 + 100}ms` : "0ms",
                        }}
                      >
                        {item.name}
                      </button>
                    )
                  }

                  const isActive =
                    item.href === "/"
                      ? pathname === "/"
                      : pathname === item.href || pathname?.startsWith(`${item.href}/`)

                  return (
                    <Link
                      key={item.name}
                      href={item.href}
                      aria-current={isActive ? "page" : undefined}
                      className={`rounded-lg px-3 py-3 text-left transition-all duration-300 cursor-pointer transform hover:scale-[1.02] hover:translate-x-1 ${
                        isActive
                          ? "font-semibold text-black bg-white/20"
                          : "font-medium text-black hover:text-white hover:bg-white/10"
                      } ${isOpen ? "animate-mobile-menu-item" : ""}`}
                      style={{
                        animationDelay: isOpen ? `${index * 80 + 100}ms` : "0ms",
                      }}
                      onClick={() => setIsOpen(false)}
                    >
                      {item.name}
                    </Link>
                  )
                })}
                <div className="h-px bg-white/0 my-2" />
                <button
                  className={`relative bg-white hover:bg-gray-50 text-black font-medium px-6 py-3 rounded-full flex items-center transition-all duration-300 hover:scale-105 hover:shadow-lg cursor-pointer group transform ${
                    isOpen ? "animate-mobile-menu-item" : ""
                  }`}
                  style={{
                    animationDelay: isOpen ? `${navigation.length * 80 + 150}ms` : "0ms",
                  }}
                  onClick={() => window.open("https://forms.gle/DzEbFPkoFPzMva6s5", "_blank")} // here link to be added for the join us
                >
                  <span className="mr-2">Join Us</span>
                  <ArrowRight size={16} className="transition-transform duration-300 group-hover:translate-x-1" />
                </button>
              </div>
            </div>
          </div>
        </div>
      </nav>
    </>
  )
}
