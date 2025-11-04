from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile
from aiogram.utils.keyboard import InlineKeyboardBuilder

import datetime as dt
import calendar as cal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from ..services.google_calendar import (
    list_upcoming_events,
    create_event,
    is_time_slot_available,
)
from ..utils.pdf import generate_confirmation_pdf
from ..utils.formatting import human_dt_from_iso, human_date_from_iso


router = Router()


TIMEZONE = "America/New_York"
try:
    ZONE = ZoneInfo(TIMEZONE)
except ZoneInfoNotFoundError:
    # Fallback for Windows without tzdata installed: use fixed -05:00 (EST)
    # Install tzdata to get full DST support.
    ZONE = dt.timezone(dt.timedelta(hours=-5))
BUSINESS_START = 9
BUSINESS_END = 18


class BookingStates(StatesGroup):
    summary = State()
    lesson_type = State()
    duration = State()
    date = State()
    time = State()
    attendee_name = State()


def _duration_kb() -> types.InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for mins in (30, 60, 90, 120):
        kb.button(text=f"{mins} min", callback_data=f"dur:{mins}")
    kb.adjust(3)
    return kb.as_markup()


def _type_kb() -> types.InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for t in ("Private", "Semi-Private", "Group"):
        kb.button(text=t, callback_data=f"typ:{t}")
    kb.adjust(3)
    return kb.as_markup()


def _month_calendar_kb(year: int, month: int) -> types.InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    # Header with navigation (ASCII for cross-platform rendering)
    prev_month = month - 1 or 12
    prev_year = year - 1 if month == 1 else year
    next_month = month + 1 if month < 12 else 1
    next_year = year + 1 if month == 12 else year

    kb.button(text="<", callback_data=f"nav:{prev_year}-{prev_month:02d}")
    kb.button(text=f"{cal.month_name[month]} {year}", callback_data="noop")
    kb.button(text=">", callback_data=f"nav:{next_year}-{next_month:02d}")
    kb.adjust(3)

    # Weekday header
    for d in ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]:
        kb.button(text=d, callback_data="noop")
    kb.adjust(7)

    first_weekday, days_in_month = cal.monthrange(year, month)
    today = dt.date.today()

    # Blank buttons for offset (monthrange: Monday=0)
    for _ in range((first_weekday + 6) % 7):
        kb.button(text=" ", callback_data="noop")

    for day in range(1, days_in_month + 1):
        date_obj = dt.date(year, month, day)
        text = str(day)
        if date_obj < today:
            kb.button(text=f"-{text}", callback_data="noop")
        else:
            kb.button(text=text, callback_data=f"date:{date_obj.isoformat()}")
    kb.adjust(7)
    return kb.as_markup()


def _timeslots_kb(date_obj: dt.date, duration_min: int) -> types.InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    base = dt.datetime.combine(date_obj, dt.time(hour=BUSINESS_START, minute=0))
    end_of_day = dt.datetime.combine(date_obj, dt.time(hour=BUSINESS_END, minute=0))
    step = dt.timedelta(minutes=30)
    dur = dt.timedelta(minutes=duration_min)
    any_slot = False
    while base + dur <= end_of_day:
        start_iso = base.replace(tzinfo=ZONE).isoformat()
        end_iso = (base + dur).replace(tzinfo=ZONE).isoformat()
        if is_time_slot_available(start_iso, end_iso):
            kb.button(text=base.strftime("%H:%M"), callback_data=f"time:{base.strftime('%H:%M')}")
            any_slot = True
        base += step
    if not any_slot:
        kb.button(text="No slots available", callback_data="noop")
    kb.adjust(4)
    return kb.as_markup()


@router.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer(
        "Welcome! Use /calendar to view lessons or /book to schedule."
    )


@router.message(Command("calendar"))
async def cmd_calendar(message: types.Message):
    events = list_upcoming_events()
    if not events:
        await message.answer("No upcoming events found.")
        return
    message_text = "Upcoming lessons:\n"
    for event in events:
        raw_dt = event["start"].get("dateTime")
        raw_d = event["start"].get("date")
        if raw_dt:
            when = human_dt_from_iso(raw_dt)
        elif raw_d:
            when = human_date_from_iso(raw_d)
        else:
            when = "(unknown time)"
        message_text += f"- {event['summary']} at {when}\n"
    await message.answer(message_text)


@router.message(Command("book"))
async def cmd_book(message: types.Message, state: FSMContext):
    await state.set_state(BookingStates.summary)
    # Optional suggestions
    kb = InlineKeyboardBuilder()
    for s in ("Private Lesson", "Semi-Private Lesson", "Group Lesson"):
        kb.button(text=s, callback_data=f"sum:{s}")
    kb.adjust(1)
    await message.answer("What is the lesson name?", reply_markup=kb.as_markup())


@router.message(Command("cancel"))
async def cmd_cancel(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("Booking cancelled.")


@router.callback_query(F.data.startswith("sum:"))
async def on_summary_button(cb: types.CallbackQuery, state: FSMContext):
    summary = cb.data.split(":", 1)[1]
    await state.update_data(summary=summary)
    await state.set_state(BookingStates.duration)
    await cb.message.edit_text("Choose duration:", reply_markup=_duration_kb())
    await cb.answer()


@router.message(BookingStates.summary)
async def on_summary_text(message: types.Message, state: FSMContext):
    await state.update_data(summary=message.text.strip())
    await state.set_state(BookingStates.lesson_type)
    await message.answer("Select lesson type:", reply_markup=_type_kb())


@router.callback_query(F.data.startswith("typ:"))
async def on_type(cb: types.CallbackQuery, state: FSMContext):
    lesson_type = cb.data.split(":", 1)[1]
    await state.update_data(lesson_type=lesson_type)
    await state.set_state(BookingStates.duration)
    await cb.message.edit_text("Choose duration:", reply_markup=_duration_kb())
    await cb.answer()


@router.callback_query(F.data.startswith("dur:"))
async def on_duration(cb: types.CallbackQuery, state: FSMContext):
    mins = int(cb.data.split(":", 1)[1])
    await state.update_data(duration=mins)
    today = dt.date.today()
    await state.set_state(BookingStates.date)
    await cb.message.edit_text(
        "Pick a date:", reply_markup=_month_calendar_kb(today.year, today.month)
    )
    await cb.answer()


@router.callback_query(F.data.startswith("nav:"), BookingStates.date)
async def on_nav_month(cb: types.CallbackQuery, state: FSMContext):
    ym = cb.data.split(":", 1)[1]
    year, month = map(int, ym.split("-"))
    await cb.message.edit_text(
        "Pick a date:", reply_markup=_month_calendar_kb(year, month)
    )
    await cb.answer()


@router.callback_query(F.data.startswith("date:"), BookingStates.date)
async def on_pick_date(cb: types.CallbackQuery, state: FSMContext):
    date_str = cb.data.split(":", 1)[1]
    date_obj = dt.date.fromisoformat(date_str)
    await state.update_data(date=date_obj.isoformat())
    data = await state.get_data()
    duration = int(data.get("duration", 60))
    await state.set_state(BookingStates.time)
    await cb.message.edit_text(
        f"Select a time for {date_str}:",
        reply_markup=_timeslots_kb(date_obj, duration),
    )
    await cb.answer()


@router.callback_query(F.data.startswith("time:"), BookingStates.time)
async def on_pick_time(cb: types.CallbackQuery, state: FSMContext):
    time_str = cb.data.split(":", 1)[1]
    data = await state.get_data()
    date_str = data["date"]
    duration = int(data.get("duration", 60))
    await state.update_data(time=time_str)

    # Ask for attendee name
    await state.set_state(BookingStates.attendee_name)
    await cb.message.edit_text("Enter attendee name:")
    await cb.answer()


@router.message(BookingStates.attendee_name)
async def on_attendee_name(message: types.Message, state: FSMContext):
    name = message.text.strip()
    if len(name) < 2:
        await message.answer("Please enter a valid name (at least 2 characters).")
        return
    await state.update_data(attendee_name=name)
    await _create_event_and_confirm(message, state, email=None)


async def _create_event_and_confirm(target: types.Message, state: FSMContext, email: str | None):
    data = await state.get_data()
    # Prevent duplicate processing if user taps/clicks twice
    if data.get("booking_lock"):
        await target.answer("Processing your booking, please wait...")
        return
    await state.update_data(booking_lock=True)
    summary = data.get("summary", "Lesson")
    lesson_type = data.get("lesson_type", "Private")
    duration = int(data.get("duration", 60))
    date_str = data.get("date")
    time_str = data.get("time")
    start_dt = dt.datetime.fromisoformat(f"{date_str} {time_str}").replace(tzinfo=ZONE)
    end_dt = start_dt + dt.timedelta(minutes=duration)

    start_iso = start_dt.isoformat()
    end_iso = end_dt.isoformat()

    if not is_time_slot_available(start_iso, end_iso):
        await target.answer("That slot just got booked. Please /book again.")
        await state.clear()
        return

    attendee_emails = None
    final_summary = f"{summary} ({lesson_type})"
    attendee_name = data.get("attendee_name")
    description_lines = [
        f"Type: {lesson_type}",
        f"Duration: {duration} minutes",
    ]
    if attendee_name:
        description_lines.append(f"Attendee: {attendee_name}")
    description = "\n".join(description_lines)
    try:
        event = create_event(
            start_iso,
            end_iso,
            final_summary,
            attendee_emails=attendee_emails,
            send_invites=False,
            description=description,
        )

        pdf_bytes = generate_confirmation_pdf(
            summary=event["summary"],
            start=event["start"]["dateTime"],
            end=event["end"]["dateTime"],
            attendee_email=attendee_name,
            lesson_type=lesson_type,
            duration_min=duration,
        )
        pdf = BufferedInputFile(pdf_bytes, filename="booking_confirmation.pdf")

        start_h = human_dt_from_iso(event["start"]["dateTime"]) 
        end_h = human_dt_from_iso(event["end"]["dateTime"]) 

        await target.answer(
            f"Booked '{event['summary']}' for {start_h} to {end_h}."
        )
        await target.answer_document(pdf)
        await state.clear()
    except Exception as e:
        # Release the lock so user can retry
        await state.update_data(booking_lock=False)
        await target.answer("Sorry, failed to create the event. Please try again.")


@router.message(Command("health"))
async def cmd_health(message: types.Message):
    try:
        items = list_upcoming_events(max_results=1)
        ok = "OK" if items is not None else "ERR"
        await message.answer(f"Health: {ok}")
    except Exception as e:
        await message.answer(f"Health check failed: {e}")


